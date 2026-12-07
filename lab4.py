from pathlib import Path
import sqlite3
import time
import tracemalloc

import duckdb
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text


def task_1() -> None:
    print("=== ЗАДАЧА 1 ===")
    conn = sqlite3.connect("test.db")
    cur = conn.cursor()

    cur.executescript("""
    DROP TABLE IF EXISTS Teacher;
    DROP TABLE IF EXISTS School;

    CREATE TABLE School (
        School_Id INTEGER NOT NULL PRIMARY KEY,
        School_Name TEXT NOT NULL,
        Place_Count INTEGER NOT NULL
    );
    INSERT INTO School VALUES
        ('1', 'Протон', 200),
        ('2', 'Преспектива', 300),
        ('3', 'Спектр', 400),
        ('4', 'Содружество', 500);

    CREATE TABLE Teacher (
        Teacher_Id INTEGER NOT NULL PRIMARY KEY,
        Teacher_Name TEXT NOT NULL,
        School_Id INTEGER NOT NULL,
        Joining_Date TEXT NOT NULL,
        Speciality TEXT NOT NULL,
        Salary INTEGER NOT NULL,
        Experience INTEGER
    );
    INSERT INTO Teacher VALUES
        ('101', 'Галина', '1', '2021-2-10', 'Физик', '40000', NULL),
        ('102', 'Мария', '1', '2018-07-23', 'Химик', '20000', NULL),
        ('103', 'Ольга', '2', '2022-05-19', 'Информатик', '25000', NULL),
        ('104', 'Полина', '2', '2017-12-28', 'Физик', '28000', NULL),
        ('105', 'Лидия', '3', '2015-06-04', 'Информатик', '42000', NULL),
        ('106', 'Анастасия', '3', '2019-09-11', 'Трудовик', '30000', NULL),
        ('107', 'Ирина', '4', '2020-08-21', 'Информатик', '32000', NULL),
        ('108', 'Виктория', '4', '2017-10-17', 'Географ', '30000', NULL);
    """)
    conn.commit()

    print("Версия SQLite:", cur.fetchone()[0] if cur.execute("SELECT sqlite_version()") else "")

    cur.execute("""
    UPDATE Teacher
    SET Experience = 2026 - CAST(substr(Joining_Date, 1, instr(Joining_Date, '-') - 1) AS INTEGER)
    """)
    conn.commit()

    for s_id, s_name, places in cur.execute("SELECT School_Id, School_Name, Place_Count FROM School"):
        print(f"Данные по школе\n- ID школы: {s_id}\n- Название школы: {s_name}\n- Количество мест: {places}\n")

    for t_id, t_name, s_id, j_date, spec, sal, exp in cur.execute(
        "SELECT Teacher_Id, Teacher_Name, School_Id, Joining_Date, Speciality, Salary, Experience FROM Teacher"
    ):
        print(
            f"Данные по учителю\n- ID Учителя: {t_id}\n- Имя учителя: {t_name}\n- ID школы: {s_id}\n"
            f"- Дата начала работы: {j_date}\n- Специализация: {spec}\n- Зарплата: {sal}\n- Опыт работы: {exp}\n"
        )

    for t_id, t_name, s_id, s_name, j_date, spec, sal, exp in cur.execute("""
        SELECT t.Teacher_Id, t.Teacher_Name, t.School_Id, s.School_Name,
               t.Joining_Date, t.Speciality, t.Salary, t.Experience
        FROM Teacher t LEFT JOIN School s ON t.School_Id = s.School_Id
    """):
        print(
            f"• ID Учителя: {t_id}\n• Имя учителя: {t_name}\n• ID школы: {s_id}\n• Название школы: {s_name}\n"
            f"• Дата начала работы: {j_date}\n• Специализация: {spec}\n• Зарплата: {sal}\n• Опыт работы: {exp}\n"
        )

    conn.close()


def task_2(db_path: str = "Students.db") -> None:
    print("=== ЗАДАЧА 2 ===")
    path = Path(db_path).resolve()
    conn = sqlite3.connect(path)

    df_students = pd.read_sql("SELECT * FROM Students", conn)
    print("Students:\n", df_students, "\n")

    max_id = int(df_students["Student_id"].max()) if not df_students.empty else 0
    new_students = pd.DataFrame({
        "Student_id": [max_id + 1, max_id + 2, max_id + 3],
        "Student_name": ["Максим Орлов", "Дарья Морозова", "Артём Волков"],
        "School_id": [1, 1, 2],
    })
    new_students.to_sql("Students", conn, if_exists="append", index=False)

    df_cars = pd.DataFrame({
        "Car": ["Toyota Camry", "BMW X5", "Kia Rio"],
        "Student_Id": new_students["Student_id"].tolist(),
    })
    df_cars.to_sql("Cars", conn, if_exists="replace", index=False)

    df_res = pd.read_sql("""
        SELECT s.Student_name AS Student_Name, c.Car AS Car
        FROM Students s INNER JOIN Cars c ON s.Student_id = c.Student_Id
    """, conn)
    print("Результат:\n", df_res)

    out_xlsx = path.parent / "task2.xlsx"
    df_res.to_excel(out_xlsx, index=False)
    print("Сохранено:", out_xlsx)
    conn.close()


def task_3() -> None:
    print("=== ЗАДАЧА 3 ===")
    engine = create_engine("sqlite:///lab.db")
    df = pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "name": ["Анна", "Борис", "Виктор", "Галина", "Денис"],
        "department": ["IT", "HR", "IT", "Finance", "Sales"],
        "salary": [150000.0, 90000.0, 180000.0, 120000.0, 110000.0],
        "hire_date": pd.to_datetime(["2020-03-10", "2021-07-15", "2019-01-20", "2022-11-01", "2023-05-12"]),
    })
    df.to_sql("employees", con=engine, if_exists="replace", index=False)

    print("read_sql_table:\n", pd.read_sql_table("employees", con=engine), "\n")
    print("read_sql_query:\n", pd.read_sql_query("SELECT id, name, salary FROM employees WHERE department = 'IT'", con=engine))


def task_4() -> None:
    print("=== ЗАДАЧА 4 ===")
    engine = create_engine("sqlite:///lab.db")
    n = 500_000
    rng = np.random.default_rng(42)
    # 3 столбца -> chunksize=300 даёт 900 параметров (безопасно для лимита SQLite 999)
    pd.DataFrame({
        "id": np.arange(1, n + 1),
        "department": rng.choice(["IT", "HR", "Finance", "Sales", "Marketing", "Support"], size=n),
        "salary": rng.integers(50_000, 250_000, size=n),
    }).to_sql("employees_big", con=engine, if_exists="replace", index=False, chunksize=300, method="multi")

    dept, min_sal = "IT", 200_000

    tracemalloc.start()
    t0 = time.perf_counter()
    df_all = pd.read_sql_query("SELECT * FROM employees_big", con=engine)
    res_pd = df_all[(df_all["department"] == dept) & (df_all["salary"] > min_sal)]
    t_pd, (_, mem_pd) = time.perf_counter() - t0, tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    t0 = time.perf_counter()
    stmt = text("SELECT * FROM employees_big WHERE department = :dept AND salary > :min_salary").bindparams(
        dept=dept, min_salary=min_sal
    )
    res_sql = pd.read_sql_query(stmt, con=engine)
    t_sql, (_, mem_sql) = time.perf_counter() - t0, tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Строк: {len(res_pd)} == {len(res_sql)}")
    print(f"Pandas: {t_pd:.4f} с, {mem_pd / 1024**2:.2f} МБ | SQL: {t_sql:.4f} с, {mem_sql / 1024**2:.2f} МБ")


def task_5() -> None:
    print("=== ЗАДАЧА 5 ===")
    engine = create_engine("sqlite:///lab.db")
    n = 2_000_000
    rng = np.random.default_rng(42)
    df_ev = pd.DataFrame({
        "event_id": np.arange(1, n + 1),
        "category": rng.choice(["click", "view", "purchase", "scroll"], size=n),
        "value": rng.uniform(1.0, 100.0, size=n).round(2),
    })

    raw = engine.raw_connection()
    raw.execute("DROP TABLE IF EXISTS events")
    raw.execute("CREATE TABLE events (event_id INTEGER, category TEXT, value REAL)")
    raw.executemany("INSERT INTO events VALUES (?, ?, ?)", df_ev.itertuples(index=False, name=None))
    raw.commit()
    raw.close()
    del df_ev

    tracemalloc.start()
    t0 = time.perf_counter()
    df_full = pd.read_sql("SELECT category, value FROM events", con=engine)
    agg_full = df_full.groupby("category")["value"].sum()
    t_full, (_, mem_full) = time.perf_counter() - t0, tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del df_full

    tracemalloc.start()
    t0 = time.perf_counter()
    agg_chunks = pd.Series(dtype="float64")
    for ch in pd.read_sql("SELECT category, value FROM events", con=engine, chunksize=100_000):
        agg_chunks = agg_chunks.add(ch.groupby("category")["value"].sum(), fill_value=0.0)
    t_ch, (_, mem_ch) = time.perf_counter() - t0, tracemalloc.get_traced_memory()
    tracemalloc.stop()

    t0 = time.perf_counter()
    agg_sql = pd.read_sql("SELECT category, SUM(value) AS total_value FROM events GROUP BY category", con=engine)
    t_sql = time.perf_counter() - t0

    print(f"Full : {t_full:.3f} с, {mem_full / 1024**2:.2f} МБ")
    print(f"Chunk: {t_ch:.3f} с, {mem_ch / 1024**2:.2f} МБ")
    print(f"SQL  : {t_sql:.3f} с\n")
    print(pd.DataFrame({
        "Full_Pandas": agg_full.round(2),
        "Chunked_Pandas": agg_chunks.round(2),
        "Direct_SQL": agg_sql.set_index("category")["total_value"].round(2),
    }))


def task_6() -> None:
    print("=== ЗАДАЧА 6 ===")
    engine = create_engine("sqlite:///lab.db")
    n = 200_000
    df = pd.DataFrame({
        "id": np.arange(n),
        "code": [f"ITEM_{i}" for i in range(n)],
        "amount": np.random.rand(n) * 1000,
    })

    t0 = time.perf_counter()
    df.to_sql("bench_default", con=engine, if_exists="replace", index=False)
    t_def = time.perf_counter() - t0

    t0 = time.perf_counter()
    df.to_sql("bench_multi", con=engine, if_exists="replace", index=False, method="multi", chunksize=300)
    t_mul = time.perf_counter() - t0

    t0 = time.perf_counter()
    with sqlite3.connect("lab.db") as conn:
        conn.execute("DROP TABLE IF EXISTS bench_native")
        conn.execute("CREATE TABLE bench_native (id INTEGER, code TEXT, amount REAL)")
        conn.executemany("INSERT INTO bench_native VALUES (?, ?, ?)", df.itertuples(index=False, name=None))
        conn.commit()
    t_nat = time.perf_counter() - t0

    t0 = time.perf_counter()
    df.to_sql("bench_mode", con=engine, if_exists="replace", index=False, method="multi", chunksize=300)
    t_rep = time.perf_counter() - t0

    t0 = time.perf_counter()
    df.to_sql("bench_mode", con=engine, if_exists="append", index=False, method="multi", chunksize=300)
    t_app = time.perf_counter() - t0

    print(f"default={t_def:.3f} с | multi={t_mul:.3f} с | executemany={t_nat:.3f} с")
    print(f"replace={t_rep:.3f} с | append={t_app:.3f} с")


def task_7() -> None:
    print("=== ЗАДАЧА 7 ===")
    engine = create_engine("sqlite:///lab.db")

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS orders_indexed"))
        conn.execute(text("""
            CREATE TABLE orders_indexed (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                amount REAL NOT NULL,
                is_paid INTEGER NOT NULL CHECK (is_paid IN (0, 1)),
                created_at TEXT NOT NULL
            )
        """))

    n = 500_000
    rng = np.random.default_rng(42)
    df_ord = pd.DataFrame({
        "order_id": np.arange(1, n + 1, dtype="int64"),
        "customer_id": rng.integers(1, 50_000, size=n, dtype="int64"),
        "status": pd.Series(rng.choice(["new", "processing", "shipped", "cancelled"], size=n), dtype="category"),
        "amount": rng.uniform(10.0, 5000.0, size=n).round(2),
        "is_paid": rng.choice([True, False], size=n),
        "created_at": pd.date_range("2024-01-01", periods=n, freq="s").astype(str),
    })
    # 6 столбцов -> chunksize=150 даёт 900 параметров (безопасно для лимита SQLite 999)
    df_ord.to_sql("orders_indexed", con=engine, if_exists="append", index=False, method="multi", chunksize=150)

    q = "SELECT * FROM orders_indexed WHERE customer_id = 12345"

    t0 = time.perf_counter()
    for _ in range(20):
        pd.read_sql(q, con=engine)
    t_no = (time.perf_counter() - t0) / 20

    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX idx_orders_customer_id ON orders_indexed(customer_id)"))

    t0 = time.perf_counter()
    for _ in range(20):
        pd.read_sql(q, con=engine)
    t_idx = (time.perf_counter() - t0) / 20

    print(f"Без индекса: {t_no * 1000:.2f} мс | С индексом: {t_idx * 1000:.2f} мс")
    print(pd.read_sql("PRAGMA table_info(orders_indexed)", con=engine)[["name", "type", "notnull", "pk"]])


def task_8() -> None:
    print("=== ЗАДАЧА 8 ===")
    n = 200_000
    rng = np.random.default_rng(42)
    df_sales = pd.DataFrame({
        "region": rng.choice(["North", "South", "East", "West"], size=n),
        "category": rng.choice(["Electronics", "Clothing", "Food", "Books"], size=n),
        "revenue": rng.uniform(10.0, 1000.0, size=n),
        "quantity": rng.integers(1, 20, size=n),
    })
    pq = "sales_200k.parquet"
    df_sales.to_parquet(pq, index=False)

    t0 = time.perf_counter()
    df_duck = duckdb.connect().execute(f"""
        SELECT region, category, COUNT(*) AS orders_count,
               ROUND(SUM(revenue), 2) AS total_revenue, ROUND(AVG(quantity), 2) AS avg_qty
        FROM '{pq}' WHERE revenue > 100
        GROUP BY region, category ORDER BY total_revenue DESC
    """).df()
    t_duck = time.perf_counter() - t0

    engine = create_engine("sqlite:///lab.db")
    # 4 столбца -> chunksize=200 даёт 800 параметров
    df_sales.to_sql("sales_sqlite", con=engine, if_exists="replace", index=False, method="multi", chunksize=200)

    t0 = time.perf_counter()
    df_sq = pd.read_sql("SELECT * FROM sales_sqlite", con=engine)
    _ = (
        df_sq[df_sq["revenue"] > 100]
        .groupby(["region", "category"], as_index=False)
        .agg(orders_count=("revenue", "count"), total_revenue=("revenue", "sum"), avg_qty=("quantity", "mean"))
        .sort_values("total_revenue", ascending=False)
    )
    t_sq = time.perf_counter() - t0

    print(f"DuckDB/Parquet: {t_duck * 1000:.2f} мс | SQLite->Pandas: {t_sq * 1000:.2f} мс\n", df_duck.head())


def task_9() -> None:
    print("=== ЗАДАЧА 9 ===")
    engine = create_engine("sqlite:///lab.db")

    pd.DataFrame({
        "id": range(1, 11),
        "name": [f"Сотрудник_{i}" for i in range(1, 11)],
        "department": ["IT", "HR", "IT", "Finance", "Sales", "IT", "HR", "Sales", "Finance", "IT"],
        "salary": [180000, 75000, 220000, 130000, 95000, 145000, 80000, 115000, 160000, 250000],
        "hire_date": [
            "2019-05-10", "2023-01-15", "2018-11-01", "2021-06-20", "2024-02-01",
            "2020-09-12", "2022-03-30", "2021-12-10", "2017-04-18", "2016-08-25",
        ],
        "internal_notes": ["note"] * 10,
        "is_active": [1, 1, 1, 1, 0, 1, 1, 1, 0, 1],
    }).to_sql("raw_employees", con=engine, if_exists="replace", index=False)

    df_ext = pd.read_sql(
        text("SELECT id, name, department, salary, hire_date FROM raw_employees WHERE is_active = :active").bindparams(active=1),
        con=engine,
    )

    df_tr = df_ext.copy()
    df_tr["salary_grade"] = pd.cut(
        df_tr["salary"], bins=[0, 100_000, 170_000, float("inf")],
        labels=["Junior / Base", "Middle / Standard", "Senior / High"],
    ).astype(str)
    h_dt = pd.to_datetime(df_tr["hire_date"])
    df_tr["tenure_years"] = ((pd.Timestamp("2026-12-07") - h_dt).dt.days / 365.25).round(1)
    df_tr["hire_date"] = h_dt.dt.strftime("%Y-%m-%d")

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS employees_mart"))
        conn.execute(text("""
            CREATE TABLE employees_mart (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL,
                salary REAL NOT NULL, hire_date TEXT NOT NULL,
                salary_grade TEXT NOT NULL, tenure_years REAL NOT NULL
            )
        """))

    df_tr.to_sql("employees_mart", con=engine, if_exists="append", index=False, method="multi", chunksize=100)

    summary = pd.read_sql("""
        SELECT department, salary_grade, COUNT(*) AS emp_count,
               ROUND(AVG(salary), 0) AS avg_salary, ROUND(AVG(tenure_years), 1) AS avg_tenure
        FROM employees_mart GROUP BY department, salary_grade ORDER BY department, avg_salary DESC
    """, con=engine)

    print("Витрина:\n", df_tr, "\n\nАгрегация:\n", summary)


if __name__ == "__main__":
    tasks = {1: task_1, 2: task_2, 3: task_3, 4: task_4, 5: task_5, 6: task_6, 7: task_7, 8: task_8, 9: task_9}
    for i in range(1, 10):
        tasks[i]()