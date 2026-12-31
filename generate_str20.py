#!/usr/bin/env python3
"""Build a synthetic 19-autosomal-STR + Amel SQLite dataset. Python 3.9+.

From HE_STR:
  python3 generate_str20.py
  python3 generate_str20.py --base-db data/profiles.sqlite --out data/extended20
  python3 generate_str20.py --xy-prob 0.5 --out data/balanced20
  python3 generate_str20.py --check --out data/panel20
Only --xlsx requires openpyxl. No CE names or individual records are imported.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from collections import Counter
from contextlib import closing
from decimal import Decimal
from functools import lru_cache
from itertools import accumulate, islice
from pathlib import Path
import random
import re
import sqlite3
import sys

ORIGINAL = (
    "TPOX", "D2S1338", "D3S1358", "FGA", "D5S818", "CSF1PO",
    "D6S1043", "D7S820", "D8S1179", "TH01", "vWA", "D12S391",
    "D13S317", "D16S539", "D18S51", "D19S433", "PentaD",
)
STR = ORIGINAL + ("PentaE", "D21S11")
FIELDS = STR + ("Amel",)
BATCH = 20000
# Sample_CE_Result.xlsx, SampleList, F2:F1183 / N2:N1183 / Q2:Q1183.
# The first two distributions count copies. Amel counts whole calls.
CE = {
    "PentaE": {"source": "Penta E", "rows": 1182, "missing": 20, "single_numeric": 111,
               "counts": {"5.0":125, "8.0":10, "9.0":21, "10.0":113, "11.0":395,
                          "12.0":306, "13.0":133, "14.0":169, "15.0":208, "16.0":164,
                          "17.0":167, "18.0":169, "19.0":113, "20.0":93, "21.0":62,
                          "22.0":39, "23.0":20, "24.0":13, "25.0":1, "26.0":1, "27.0":2}},
    "D21S11": {"source": "D21S11", "rows": 1182, "missing": 5, "single_numeric": 221,
               "counts": {"27.0":5, "28.0":101, "28.2":4, "29.0":611, "29.2":4,
                          "30.0":615, "30.2":20, "30.3":7, "31.0":221, "31.2":176,
                          "32.0":78, "32.2":390, "33.0":8, "33.2":101, "34.0":1, "34.2":12}},
    "Amel": {"source": "Amel", "rows": 1182, "missing": 1, "counts": {"XX":1, "XY":1180}},
}


def label(value):
    text = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9])?", text):
        raise ValueError(f"无效等位基因标签 {text!r}")
    return format(Decimal(text), ".1f")


@lru_cache(maxsize=8192)
def pair(text):
    parts = str(text).split("|")
    if len(parts) != 2:
        raise ValueError("库内常染色体分型应为 a|b，纯合子也保留两份")
    return "|".join(sorted(map(label, parts), key=Decimal))


def read_ce(path):
    if not path:
        return CE
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ValueError("--xlsx 需要 openpyxl。不指定 --xlsx 时直接使用内置汇总。") from exc
    from zipfile import BadZipFile
    try:
        book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    except BadZipFile as exc:
        raise ValueError("无法解析 Excel 文件") from exc
    out = {}
    try:
        sheet = book["SampleList"]
        header = [str(x).strip() for x in next(sheet.values)]
        for name, ref in CE.items():
            source = ref["source"]
            if header.count(source) != 1:
                raise ValueError(f"应有一列 {source}")
            col = header.index(source) + 1
            counts = Counter()
            rows = missing = single = 0
            for (v,) in sheet.iter_rows(min_row=2, min_col=col, max_col=col, values_only=True):
                rows += 1
                if v is None or not str(v).strip():
                    missing += 1
                    continue
                text = str(v).strip().replace("，", ",").replace(" ", "")
                if name == "Amel":
                    # Simulation convention only. A single X call is not proof of a person's sex.
                    token = text.upper().replace(",", "").replace("|", "")
                    if token not in {"X", "XX", "XY", "YX"}:
                        raise ValueError(f"第 {rows+1} 行 Amel 标记无法识别")
                    counts["XY" if "Y" in token else "XX"] += 1
                else:
                    parts = text.split(",")
                    if len(parts) == 1:
                        single += 1
                        parts *= 2
                    if len(parts) != 2:
                        raise ValueError(f"第 {rows+1} 行 {source} 分型异常")
                    counts.update(label(x) for x in parts)
            if not counts:
                raise ValueError(f"{source} 无可用分型")
            out[name] = dict(source=source, rows=rows, missing=missing, counts=dict(counts))
            if name != "Amel":
                out[name]["single_numeric"] = single
    finally:
        book.close()
    return out


def normalized(weights):
    if not weights or any(not math.isfinite(x) or x < 0 for x in weights.values()):
        raise ValueError("频率必须是非负有限数")
    total = math.fsum(weights.values())
    if total <= 0:
        raise ValueError("频率总和必须大于零")
    return {k: weights[k]/total for k in sorted(weights, key=Decimal)}


def targets(distribution, ce):
    result = {}
    for line in distribution.read_text(encoding="utf-8-sig").splitlines():
        tokens = line.split()
        if not tokens or tokens[0] not in ORIGINAL:
            continue
        name = tokens[0]
        if name in result:
            raise ValueError(f"重复的位点 {name}")
        freq = {}
        for field in tokens[1:]:
            a, p = field.split(":")
            a = label(a)
            if a in freq:
                raise ValueError(f"重复的标签 {name} {a}")
            freq[a] = float(p)
        if abs(math.fsum(freq.values())-1) > 0.001:
            raise ValueError(f"{name} 的频率和与 1 相差过大")
        result[name] = normalized(freq)
    missing = set(ORIGINAL) - result.keys()
    if missing:
        raise ValueError(f"原频率文件缺少位点 {sorted(missing)}")
    for name in STR[len(ORIGINAL):]:
        result[name] = normalized(ce[name]["counts"])
    return result


def open_readonly(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def base_info(db):
    cols = db.execute("PRAGMA table_info(profiles)").fetchall()
    names = {c[1] for c in cols}
    if [(c[1], c[2].upper()) for c in cols if c[5]] != [("sample_id", "INTEGER")]:
        raise ValueError("只支持 sample_id 为 INTEGER PRIMARY KEY 的合成库")
    for panel in (ORIGINAL, STR):
        if names == {"sample_id", *panel}:
            n = db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
            if n == 0:
                raise ValueError("源库为空")
            return panel, n
    raise ValueError("源库必须为原 17 或 19 位点纯合成库，不接受混有 CE 原始记录的库")


def str_drawer(freq, rng):
    # Two independent allele draws, followed by an unordered-pair lookup.
    labels = list(freq)
    lookup = [[f"{labels[min(i,j)]}|{labels[max(i,j)]}" for j in range(len(labels))]
              for i in range(len(labels))]
    dist = list(accumulate(freq.values()))
    def draw(n):
        values = iter(rng.choices(range(len(labels)), cum_weights=dist, k=2*n))
        return [lookup[i][j] for i, j in zip(values, values)]
    return draw


def schema(db):
    columns = ", ".join(f'"{locus}" TEXT NOT NULL' for locus in STR)
    db.execute(f"""CREATE TABLE profiles(sample_id INTEGER PRIMARY KEY, {columns},
                   Amel TEXT NOT NULL CHECK(Amel IN ('XX','XY')))""")
    db.executescript("""
        CREATE TABLE generation_metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE locus_info(locus TEXT PRIMARY KEY, source TEXT, ploidy INTEGER, allele_count INTEGER);
        CREATE TABLE allele_frequency(locus TEXT, allele TEXT, target_frequency REAL,
            observed_copy_count INTEGER, observed_frequency REAL, absolute_error REAL,
            PRIMARY KEY(locus,allele));
        CREATE TABLE amel_frequency(marker TEXT PRIMARY KEY, target_frequency REAL,
            observed_count INTEGER, observed_frequency REAL);
    """)


def generate(db, base, panel, n, freq, rate, seed):
    schema(db)
    counts = {x:Counter() for x in STR}
    marker = Counter()
    rng = random.Random(f"{seed}/Amel")
    samplers = {x:str_drawer(freq[x], random.Random(f"{seed}/{x}")) for x in STR if x not in panel}
    if base is not None:
        fields = ", ".join(f'"{x}"' for x in panel)
        data = base.execute(f"SELECT sample_id, {fields} FROM profiles ORDER BY sample_id")
    sql = "INSERT INTO profiles VALUES (" + ",".join("?" for _ in range(21)) + ")"
    for start in range(0, n, BATCH):
        size = min(n-start, BATCH)
        if base is None:
            ids = range(start+1, start+size+1)
            cols = []
        else:
            chunk = list(islice(data, size))
            if len(chunk) != size:
                raise ValueError("源库条数与读取结果不符")
            ids, *existing = zip(*chunk)
            cols = [list(map(pair, values)) for values in existing]
        cols.extend(draw(size) for draw in samplers.values())
        for locus, col in zip(STR, cols):
            counts[locus].update(col)
        amel = ["XY" if rng.random() < rate else "XX" for _ in range(size)]
        marker.update(amel)
        db.executemany(sql, zip(ids, *cols, amel))
        if (start+size) % 200000 == 0 or start+size == n:
            print(f"已生成 {start+size:,} / {n:,}", flush=True)
    for locus in STR:
        copies = Counter()
        for val, k in counts[locus].items():
            a,b = val.split("|")
            copies[a] += k
            copies[b] += k
        if sum(copies.values()) != 2*n:
            raise ValueError(f"{locus} 拷贝数不符")
        source = "preserved" if locus in panel else ("original17" if locus in ORIGINAL else "CE")
        alleles = sorted(freq[locus].keys() | copies.keys(), key=Decimal)
        db.execute("INSERT INTO locus_info VALUES (?,?,2,?)", (locus, source, len(alleles)))
        for a in alleles:
            expected = freq[locus].get(a, 0.0)
            observed = copies[a] / (2*n)
            db.execute("INSERT INTO allele_frequency VALUES (?,?,?,?,?,?)",
                       (locus,a,expected,copies[a],observed,abs(expected-observed)))
    for m, p in (("XX",1-rate),("XY",rate)):
        db.execute("INSERT INTO amel_frequency VALUES (?,?,?,?)", (m,p,marker[m],marker[m]/n))
    meta = dict(sample_count=n, random_seed=seed, autosomal_count=19, marker="Amel",
                field_count=20, preserved_loci=len(panel), xy_probability=rate,
                python=sys.version.split()[0], synthetic_only=True)
    db.executemany("INSERT INTO generation_metadata VALUES (?,?)", ((k,str(v)) for k,v in meta.items()))
    db.commit()
    return meta


def put_json(path,obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf-8")


def check(out):
    config = json.loads((out/"config.json").read_text(encoding="utf-8"))
    q = json.loads((out/"query.json").read_text(encoding="utf-8"))
    if config["panel"] != list(FIELDS) or config["autosomal_loci"] != list(STR) or set(q)!=set(FIELDS):
        raise ValueError("配置或示例查询的面板不一致")
    with closing(open_readonly(out/config["database"])) as db:
        if db.execute("PRAGMA quick_check").fetchall()!=[("ok",)]:
            raise ValueError("SQLite 结构检查失败")
        if [r[1] for r in db.execute("PRAGMA table_info(profiles)")] != ["sample_id",*FIELDS]:
            raise ValueError("profiles 结构检查失败")
        n = db.execute("SELECT count(*) FROM profiles").fetchone()[0]
        meta = dict(db.execute("SELECT * FROM generation_metadata"))
        totals = dict(db.execute("SELECT locus,SUM(observed_copy_count) FROM allele_frequency GROUP BY locus"))
        if n != int(meta["sample_count"]) or totals != dict.fromkeys(STR,2*n):
            raise ValueError("样本数或 19 个常染色体位点的拷贝数有误")
        actual = Counter(dict(db.execute("SELECT Amel,COUNT(*) FROM profiles GROUP BY Amel")))
        saved = dict(db.execute("SELECT marker,observed_count FROM amel_frequency"))
        if set(saved)!={"XX","XY"} or sum(actual.values())!=n or any(actual[k]!=v for k,v in saved.items()):
            raise ValueError("Amel 分类计数检查失败")
        where = " AND ".join(f'"{k}"=?' for k in FIELDS)
        hits = [r[0] for r in db.execute(f"SELECT sample_id FROM profiles WHERE {where}",
                                         [q[k] for k in FIELDS])]
        first = db.execute("SELECT MIN(sample_id) FROM profiles").fetchone()[0]
        if first not in hits:
            raise ValueError("完整 20 字段明文回查失败")
        print(f"PASS  N={n:,}  STR=19  Amel=1  XX={actual['XX']:,}  XY={actual['XY']:,}")
        print(f"20 字段 SQL 明文核验命中 {len(hits)} 条，含编号 {first}")
        return {"N":n,"Amel":saved,"sample_id":first,"exact_hits":len(hits)}


def run(args):
    out = args.out
    if args.check:
        check(out)
        return
    if out.exists():
        raise ValueError(f"{out} 已存在。请用 --check 核验，或用 --out 指定一个新目录")
    ce = read_ce(args.xlsx)
    freq = targets(args.distribution, ce)
    nums = ce["Amel"]["counts"]
    rate = args.xy_prob if args.xy_prob is not None else nums.get("XY",0)/sum(nums.values())
    if not 0 <= rate <= 1:
        raise ValueError("--xy-prob 必须在 [0,1] 内")
    if args.count is not None and args.count <= 0:
        raise ValueError("--count 必须为正整数")
    source = open_readonly(args.base_db) if args.base_db else None
    try:
        if source is not None:
            source.execute("BEGIN")
            panel,n = base_info(source)
        else:
            panel,n = (),args.count or 1000000
        print(f"保留原有 {len(panel)} 个位点。Amel 目标 XY 比例 {rate:.8%}")
        out.mkdir(parents=True, exist_ok=False)
        (out/".gitignore").write_text("*\n",encoding="utf-8")
        # Publish a complete database only after validating the new data.
        tmp = out/"building.sqlite"
        with closing(sqlite3.connect(tmp)) as db:
            meta = generate(db, source, panel, n, freq, rate, args.seed)
            row = db.execute("SELECT * FROM profiles ORDER BY sample_id LIMIT 1").fetchone()
            err = dict(db.execute("SELECT locus, MAX(absolute_error) FROM allele_frequency GROUP BY locus"))
        tmp.rename(out/"profiles.sqlite")
    finally:
        if source is not None:
            source.close()
    dist = "STRDistribution_autosomal19.txt"
    with (out/dist).open("w",encoding="utf-8",newline="\n") as f:
        for name in STR:
            f.write("\t".join([name]+[f"{k}:{p:.17g}" for k,p in freq[name].items()])+"\n")
    cfg = {}
    if args.config.is_file():
        old = json.loads(args.config.read_text(encoding="utf-8-sig"))
        cfg = {k:old[k] for k in ("alpha","he") if k in old}
    cfg.update(panel=list(FIELDS), autosomal_loci=list(STR), max_missing=2,
               missing_applies_to="autosomal_loci", marker="Amel", marker_required=True,
               marker_values=["XX","XY"], rmp_loci=list(STR),
               database="profiles.sqlite", distribution=dist, paths_relative_to="config")
    put_json(out/"config.json", cfg)
    put_json(out/"query.json", dict(zip(FIELDS,row[1:])))
    verification = check(out)
    put_json(out/"report.json",dict(metadata=meta, ce_source="xlsx" if args.xlsx else "embedded_counts",
             ce_aggregate=ce, amel_sampling="override" if args.xy_prob is not None else "CE",
             max_abs_frequency_error=err, verified=verification))
    print(f"生成并核验完成。输出目录 {out.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="生成 19 个常染色体 STR 加 1 个 Amel 标记的合成数据")
    parser.add_argument("--out", type=Path, default=Path("data/panel20"), help="新建目录，默认 data/panel20")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--count", type=int, help="全新生成条数，默认 1000000")
    group.add_argument("--base-db", type=Path, help="保留 17 或 19 位点合成库的编号和分型")
    parser.add_argument("--distribution", type=Path, default=Path("data/STRDistribution.txt"))
    parser.add_argument("--config", type=Path, default=Path("config.json"), help="从旧配置读取 alpha 和 he")
    parser.add_argument("--seed", type=int, default=20261215)
    parser.add_argument("--xy-prob", type=float, help="XY 模拟概率，默认按工作表非空标记分布")
    parser.add_argument("--xlsx", type=Path, help="可选，替代脚本内置的 Excel 汇总计数")
    parser.add_argument("--check", action="store_true", help="只读核验现有输出和示例分型")
    args=parser.parse_args()
    try:
        run(args)
    except (OSError,ValueError,KeyError,sqlite3.Error) as error:
        parser.exit(2,f"未完成。{error}\n")


if __name__ == "__main__":
    main()
