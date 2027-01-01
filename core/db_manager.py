import sqlite3
from core import utils
from pathlib import Path
import numpy as np
from datetime import datetime, timezone
from babel.dates import format_datetime
import os
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
DB_PATH = PROJECT_ROOT / 'database' / 'info.db'
DEFAULTS = {
    "schema_version": "1",
    "last_run_id":    "0",
    "fit_run_id":     "0",
}
KIND_COL = {"cluster": "cluster_feature", "search": "search_feature"}
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        create_metadata(conn)
        create_contents(conn)
        create_files(conn)
        create_pending_view(conn)
        create_selections(conn)
        conn.executemany(
            "INSERT OR IGNORE INTO metadata(key, value) VALUES (?, ?)",
            list(DEFAULTS.items()),
        )
    
        
def check_dim(model_name):
    dim=utils.get_model_dim(model_name=model_name)
    old_dim=get_metadata("feature_dim")
    if old_dim is None:
        save_metadata("feature_dim",str(dim))
    elif dim!=int(old_dim):
        clear_feature_label()
        save_metadata("feature_dim",str(dim))

def create_contents(conn):
    conn.execute('''
    CREATE TABLE IF NOT EXISTS contents (
        exact_hash TEXT PRIMARY KEY,        -- SHA-256 唯一
        cluster_feature BLOB,               -- 存聚类特征向量
        search_feature BLOB,                -- 存搜索特征向量
        label integer NOT NULL default  -2, -- 聚类标签，-2表示未聚类，-1表示噪声点，>=0表示聚类标签
        run_id integer NOT NULL default -1  -- 聚类运行的 ID，-1 表示未聚类
    )
    ''')
    # conn.execute("create index if not exists idx_contents_id_path on contents(id, path);")

def create_files(conn):

        conn.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id       INTEGER PRIMARY KEY AUTOINCREMENT, 
            path     TEXT UNIQUE NOT NULL,
            size     INTEGER NOT NULL DEFAULT 0,
            mtime_ns INTEGER NOT NULL DEFAULT 0,
            exact_hash     TEXT REFERENCES contents(exact_hash) ON DELETE SET NULL
        );  
        ''')
def create_metadata(conn):

    conn.execute('''
    CREATE TABLE IF NOT EXISTS metadata (
        key TEXT PRIMARY KEY,
        value TEXT
    );  
    ''')

def create_pending_view(conn):
        conn.execute("DROP VIEW IF EXISTS pending")
        conn.execute("""
            CREATE VIEW pending AS
            SELECT f.id AS file_id, f.path, NULL AS hash, 0 AS stage
            FROM files f
            WHERE f.hash IS NULL
            UNION
            SELECT NULL, NULL, c.hash, 1
            FROM contents c
            WHERE c.cluster_feature IS NULL OR c.search_feature IS NULL
        """)

def create_selections(conn):
        conn.execute('''
        CREATE TABLE IF NOT EXISTS selections (
            hash TEXT PRIMARY KEY
        );  
        ''')

def get_labels(hashlist)->np.ndarray:
    result = np.full(len(hashlist), -2, dtype=np.int32) 
    with sqlite3.connect(DB_PATH) as conn:
        # conn.executemany('''
        #         updata photos
        #         set path=?
        #         where exact_hash=?
        #         ''',zip(pathlist,hashlist))
        placeholders = ','.join(['?'] * len(hashlist))
        sql=f'''
                select exact_hash,label
                from contents
                where exact_hash In({placeholders})
                '''
        cursor=conn.execute(sql,hashlist)
        rows = cursor.fetchall()
        hash_to_label = {h: label for h, label in rows}
        for i,h in enumerate(hashlist):
            if h in hash_to_label:
                result[i]=hash_to_label[h]
    return result

def save_labels(hashlist,labels,fit_run=False):
    if len(hashlist) == 0:
        return None
    labels = np.asarray(labels).astype(np.int32).tolist()
    if len(hashlist) != len(labels):
        raise ValueError("hashlist 和 labels 长度不一致")
    with sqlite3.connect(DB_PATH) as conn:
        last = conn.execute(
            "SELECT value FROM metadata WHERE key='last_run_id'").fetchone()
        run_id = int(last[0]) + 1 if last else 1
        conn.execute("UPDATE metadata SET value=? WHERE key='last_run_id'", (run_id,))
        if fit_run:
            conn.execute("UPDATE metadata SET value=? WHERE key='fit_run_id'", (run_id,))
        conn.executemany(f'''
                            update contents set label=?,run_id=? where exact_hash=?
                        ''',[(label, run_id, h) for h, label in zip(hashlist, labels)])
        return run_id

def save_metadata(key,value):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''
            insert or replace into metadata(key,value) 
            values (?,?)
            ''',(key,str(value)))

def get_metadata(key):
    with sqlite3.connect(DB_PATH) as conn:
        cursor=conn.execute('''
                select value 
                from metadata
                where key=?
                ''',(key,))   
        row=cursor.fetchone()
        return row[0] if  row else None

def get_untrained_and_total()->tuple[int,int]:

    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT value FROM metadata WHERE key='fit_run_id'").fetchone()
        fit_run = int(row[0]) if row else 0
        cursor=conn.execute('''
                select count(*)
                from contents c join selections b on c.exact_hash==b.hash
                where run_id<?
                ''',(fit_run,))
        untrained=int(cursor.fetchone()[0])
        cursor=conn.execute('''
                        select count(*)
                        from selections
                        ''')
        total=int(cursor.fetchone()[0])
    return untrained,total

# def insert_contents(pathlist,hashlist):
#     if len(pathlist) != len(hashlist):
#         raise ValueError("pathlist 和 hashlist 长度必须一致")
#     with sqlite3.connect(DB_PATH) as conn:
#         for path, hash_val in zip(pathlist, hashlist):
#             # 第一步：尝试根据 hash 更新路径（新路径可能与其他记录的 path 冲突）
#             try:
#                 cursor = conn.execute(
#                     'UPDATE contents SET path = ? WHERE exact_hash = ?',
#                     (path, hash_val)
#                 )
#                 # 如果影响行数为 0，说明 hash 不存在，需要插入
#                 if cursor.rowcount == 0:
#                     # 第二步：尝试插入，若 path 冲突则忽略（INSERT OR IGNORE 会自动处理）
#                     conn.execute(
#                         'INSERT OR IGNORE INTO contents (path, exact_hash) VALUES (?, ?)',
#                         (path, hash_val)
#                     )
#                     conn.execute(
#                         'INSERT OR IGNORE INTO clusterData(exact_hash) VALUES (?)',
#                         (hash_val,)
#                     )
#             except sqlite3.IntegrityError:
#                 # 更新时因 path 唯一约束失败（新路径已被其他记录占用），忽略此记录，保持原状
#                 # 也可以在这里记录日志或做其他处理，但简单跳过
#                 pass

def save_feature(hashlist,features=None, kind="cluster"):
    if len(features)==0:
        return 0
    features=np.asarray(features)
    
    if features.dtype != np.float32:
        features = features.astype(np.float32)
    #feature_dim=features.shape[1]
    #save_metadata("feature_dim",feature_dim)
    with sqlite3.connect(DB_PATH) as conn:
        data_and_hash=[]
        for i,h in enumerate(hashlist):
            
            blob=features[i].tobytes()
            data_and_hash.append((h,blob))
        if kind=="cluster":
            conn.executemany('''
                            INSERT INTO contents (exact_hash, cluster_feature) VALUES (?, ?)
                            ON CONFLICT(exact_hash) DO UPDATE SET cluster_feature = excluded.cluster_feature
                        ''', data_and_hash)
        elif kind=="search":
            conn.executemany('''
                            INSERT INTO contents (exact_hash, search_feature) VALUES (?, ?)
                            ON CONFLICT(exact_hash) DO UPDATE SET search_feature = excluded.search_feature
                        ''', data_and_hash)
        return conn.total_changes

def get_feature(hashlist,kind="cluster")->np.ndarray:
    col = KIND_COL[kind]
    hash_to_feat = {}
    hashlist=np.asarray(hashlist)
    if len(hashlist)==0:
        return None

    
    with sqlite3.connect(DB_PATH) as conn:
        hash_to_feat = {}
        for i in range(0, len(hashlist), 500):
            chunk = hashlist[i:i+500]
            q = ','.join(['?'] * len(chunk))
            rows = conn.execute(f"SELECT exact_hash,{col} FROM contents WHERE exact_hash IN ({q})", chunk).fetchall()
            hash_to_feat.update({h: np.frombuffer(b, np.float32) for h, b in rows if b is not None})
        if not hash_to_feat:
            return np.full((len(hashlist), 0), np.nan, np.float32)
        dim = len(next(iter(hash_to_feat.values())))
        result_list =np.full((len(hashlist), dim), np.nan, np.float32)
        for i,h in enumerate(hashlist):
            v = hash_to_feat.get(h)
            if v is not None:
                result_list[i] = v
    return result_list
def get_all_search_feature()->tuple[np.ndarray, np.ndarray]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT exact_hash, search_feature FROM contents WHERE search_feature IS NOT NULL").fetchall()
        return [h for h, _ in rows], np.vstack([np.frombuffer(b, np.float32) for _, b in rows])

def update_run_id(hashlist,fit_run = False):
    if len(hashlist)==0:
        return
    last_run_id=get_metadata("last_run_id")
    run_id=int(last_run_id)+1
    save_metadata("last_run_id",run_id)
    if fit_run:
        save_metadata("fit_run_id",run_id)
    with sqlite3.connect(DB_PATH) as conn:
        sql = "UPDATE contents SET run_id = ? WHERE exact_hash = ?"
        conn.executemany(sql,[(str(run_id), h) for h in hashlist])
        return conn.total_changes


def set_selections(hashlist):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("delete from selections")
        conn.executemany("insert or ignore into selections(hash) values (?)",
                         [(h,) for h in hashlist])     # executemany 无参数上限问题

def update_run_time():
       
    now = datetime.now(timezone.utc).astimezone()
    save_metadata("run_time_at",now)
    return now.isoformat()


def get_run_time() -> str | None:
    """
    read run_time_at 
    """
    raw = get_metadata("run_time_at")
    if raw is None:
        return None
    return raw

def get_last_run():
    last_run_id = get_metadata("last_run_id")
    with sqlite3.connect(DB_PATH) as conn:
        cursor=conn.execute('''
            SELECT MIN(f.path) AS path, c.label
            FROM contents c JOIN files f ON f.exact_hash = c.exact_hash
            WHERE c.run_id = ?
            GROUP BY c.exact_hash
        ''',(last_run_id,))
        rows=cursor.fetchall()
        paths = [row[0] for row in rows]
        labels = [row[1] for row in rows]
        return paths,labels


def clear_feature_label():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''
                        update contents set cluster_feature=null
                    ''')
        conn.execute('''
                        update contents set label=-2 
                    ''')

def cleanup_missing_paths():
    """删除磁盘上已不存在的文件对应的记录（path 或 hash 的孤儿数据）"""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT id, path FROM contents")
        rows = cursor.fetchall()
        missing_ids = [id_ for id_, path in rows if not Path(path).exists()]
        if missing_ids:
            placeholders = ','.join(['?'] * len(missing_ids))
            conn.execute(f"DELETE FROM contents WHERE id IN ({placeholders})", missing_ids)
        return len(missing_ids)

def sync_files(paths):
    """同步数据库中的文件记录与磁盘上的实际文件状态"""
    with sqlite3.connect(DB_PATH) as conn:
        known = {r[0]: (r[1], r[2]) for r in
                 conn.execute("SELECT path, size, mtime_ns FROM files")}
        ins, upd = [], []
        for p in paths:
            p = str(p)
            try:
                st = os.stat(p)
                
            except OSError:
                continue
            old = known.get(p)
            if old is None:
                ins.append((p, st.st_size, st.st_mtime_ns))
            elif old[0] != st.st_size or old[1] != st.st_mtime_ns:
                upd.append((st.st_size, st.st_mtime_ns, p))

        conn.executemany(
            "INSERT OR IGNORE INTO files(path,size,mtime_ns) VALUES(?,?,?)", ins)
        conn.executemany(
            "UPDATE files SET size=?, mtime_ns=?, exact_hash=NULL WHERE path=?", upd)
        
def prune_files():
    """删除数据库中已不存在的文件记录（path 的孤儿数据）"""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT path FROM files")
        rows = cursor.fetchall()
        missing_paths = [path for (path,) in rows if not Path(path).exists()]
        if missing_paths:
            placeholders = ','.join(['?'] * len(missing_paths))
            conn.execute(f"DELETE FROM files WHERE path IN ({placeholders})", missing_paths)
        return len(missing_paths)

def get_hashs_from_paths(paths):
    """根据路径列表获取对应的 hash 列表"""
    with sqlite3.connect(DB_PATH) as conn:
        placeholders = ','.join(['?'] * len(paths))
        sql = f"SELECT path, exact_hash FROM files WHERE path IN ({placeholders})"
        cursor = conn.execute(sql, paths)
        rows = cursor.fetchall()
        path_to_hash = {row[0]: row[1] for row in rows}
        return [path_to_hash.get(path) for path in paths]

def link(paths, hashes):
    """将文件路径与对应的哈希值进行关联"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.executemany("""
            INSERT INTO files (path, exact_hash) VALUES (?, ?)
            ON CONFLICT(path) DO UPDATE SET exact_hash = excluded.exact_hash
        """, [(str(p), h) for p, h in zip(paths, hashes)])
        conn.executemany(
            "INSERT OR IGNORE INTO contents (exact_hash) VALUES (?)",
            [(h,) for h in hashes])

def get_paths_by_hashs(hashlist):
    """根据哈希值列表获取对应的文件路径列表"""
    with sqlite3.connect(DB_PATH) as conn:
        placeholders = ','.join(['?'] * len(hashlist))
        sql = f"SELECT exact_hash, path FROM files WHERE exact_hash IN ({placeholders})"
        cursor = conn.execute(sql, hashlist)
        rows = cursor.fetchall()
        hash_to_path = {row[0]: row[1] for row in rows}
        return [hash_to_path.get(h) for h in hashlist]