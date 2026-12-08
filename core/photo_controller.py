from core import hasher,db_manager,feature_extractor,utils,cluster,dim_reducer
from config import UMAP_MODEL_PATH,HDBSCAN_MODEL_PATH,SCALER_MODEL_PATH,CLIPMODEL_NAME,CLIPPROCESSOR_NAME,RETRAIN_RATIO
import numpy as np
from transformers import ChineseCLIPProcessor, ChineseCLIPModel
from hdbscan import prediction as hdbscan_prediction
import os
import joblib
from scipy.spatial.distance import pdist
import math
extractor = feature_extractor.FeatureEngine()

# def get_label(pathlist,force=False,progress_callback=None):

#     #set parameter
#     force=True
#     n=len(pathlist)
#     batch_size=128
#     n_components=16
#     n_neighbors = max(15, min(150, int(n ** 0.5)))
#     min_dist=0.0
#     min_cluster_size = max(5, min(200, int(n ** 0.4)))    # 12k -> 110, 1.2k -> 35
#     min_samples =  max(1, int(n / 3000))

#     # batch_size = 16
#     # n_components = 15          # 从64降到15：密度景观不再扭曲
#     # n_neighbors = max(15, min(150, int(n ** 0.5)))   # 你的公式保留，不用动
#     # min_cluster_size = 7       
#     # min_samples = 2            



#     db_manager.init_db()
#     db_manager.cleanup_missing_paths()
#     feature_extractor.set_model_processor(CLIPMODEL_NAME,CLIPPROCESSOR_NAME)
#     if(len(pathlist)<=15):
#         progress_callback(0,"Too few images to cluster")
#         return
#     db_manager.check_dim(CLIPMODEL_NAME)
#     dim=utils.get_model_dim(CLIPMODEL_NAME)
#     labels= np.full(len(pathlist), -2, dtype=np.int32)
#     progress_callback(5, "Computing image hashes")
#     hashlist=[hasher.get_exact_hash(path) for path in pathlist ]
#     pathlist = np.asarray(pathlist)
#     hashlist = np.asarray(hashlist)
    
#     db_manager.insert_contents(pathlist,hashlist)
#     db_manager.set_selections(hashlist)
#     path_to_hash = {p: h for p, h in zip(pathlist, hashlist)}
#     def save_batch(batch_paths,batch_featrues, batch_index, total_batches):
#         batch_hashes=[path_to_hash[p] for p in batch_paths]
#         db_manager.save_feature(batch_hashes,batch_featrues)
#         batch_index+=1
#         total_batches+=1
#         progress_callback(15+int(batch_index/total_batches * 55), "Extracting image features {0}/{1}",batch_index+1,total_batches+1)
    
#     untrained,total=db_manager.get_untrained_and_total()
#     useExistingModel=os.path.exists(UMAP_MODEL_PATH) and\
#                     os.path.exists(HDBSCAN_MODEL_PATH) and\
#                     total-untrained > 0 and\
#                     untrained < RETRAIN_RATIO*(total-untrained) and\
#                     not force
#     if useExistingModel:
#         progress_callback(10, "Loading existing data from database")
#         labels=db_manager.get_labels(hashlist)
#         unlabeled_musk= labels==-2
#         if(np.sum(unlabeled_musk)==0):
#             return labels,db_manager.update_run_time();
#         features=db_manager.get_feature(hashlist[unlabeled_musk])
#         if features is None:
#             features=np.full((len(labels[unlabeled_musk]),dim),np.nan,dtype=np.float32)
#         unextract_musk=np.isnan(features[:,0])
#         progress_callback(15, "Start extracting image features")
#         features[unextract_musk]=feature_extractor.extract_clip_features(pathlist[unlabeled_musk][unextract_musk],save_callback=save_batch,batch_size=batch_size)
        
        
#         progress_callback(70, "Loading model")
#         umap_model = joblib.load(UMAP_MODEL_PATH)
#         hdbscan_model = joblib.load(HDBSCAN_MODEL_PATH)
        
#         progress_callback(80, "Computing with existing model")
#         lowdim = umap_model.transform(features)
#         labels[unlabeled_musk],_=hdbscan_prediction.approximate_predict(hdbscan_model,lowdim)
#         progress_callback(95, "Saving results")
#         db_manager.save_labels(hashlist,labels)
#         db_manager.update_run_id(hashlist)
#         time=db_manager.update_run_time()
#         return labels,time
#     else:
#         progress_callback(10, "Loading existing data from database")
#         features=db_manager.get_feature(hashlist)
#         if features is None:
#             features=np.full((len(labels),dim),np.nan,dtype=np.float32)
#         unextract_musk=np.isnan(features[:,0])
#         if np.sum(unextract_musk)!=0:
#             progress_callback(15, "Start extracting image features")
#             features[unextract_musk]=feature_extractor.extract_clip_features(pathlist[unextract_musk],save_callback=save_batch,batch_size=batch_size)
#             progress_callback(70, "Saving image features")
#         progress_callback(75, "Performing UMAP dimensionality reduction")
#         #lowdim,reducer_model=dim_reducer.UMAP_reduce_dim(features,n_components=n_components,n_neighbors=n_neighbors,min_dist=min_dist)
#         lowdim,_=dim_reducer.PCA_reduce_dim(features,n_components=n_components)
#         # 随机采样2000对计算距离（12k数据全算太慢，采样足够）
#         # 替换之前的 np.percentile 逻辑
#         if len(lowdim) >= 2:
#             sample_idx = np.random.choice(len(lowdim), min(2000, len(lowdim)), replace=False)
#             distances = pdist(lowdim[sample_idx])
            
#             # 计算中位距离
#             median_dist = np.median(distances)
            
#             # 核心：固定比例 0.025（即 2.5%），你之前的 0.12 就是这么来的
#             ratio = 0.025  
#             adaptive_epsilon = float(median_dist * ratio)
            
#             print(f"中位距离: {median_dist:.4f}, 自适应 epsilon 设置为: {adaptive_epsilon:.4f}")
#         else:
#             adaptive_epsilon = 0.0
       
#         progress_callback(90, "Clustering with HDBSCAN")
#         labels,cluster_model=cluster.HDBSCAN_cluster(lowdim,min_cluster_size=min_cluster_size,min_samples=min_samples,cluster_selection_epsilon= adaptive_epsilon)



#         # ==================== 诊断开始 ====================
#         from collections import Counter
        


#         print("\n" + "="*70)
#         print("【诊断】聚类结果分析")
#         print("="*70)

#         cnt = Counter(labels.tolist())
#         n_noise = cnt.pop(-1, 0)
#         n_total = len(labels)
#         n_clusters = len(cnt)
#         print(f"总图数      : {n_total}")
#         print(f"噪声        : {n_noise} ({n_noise/n_total:.1%})")
#         print(f"簇数        : {n_clusters}")

#         sizes = sorted(cnt.values(), reverse=True)
#         print(f"簇大小top20 : {sizes[:20]}")

#         buckets = [20, 50, 100, 200, 500, 1000]
#         print("簇大小分布  :")
#         prev = 0
#         for b in buckets:
#             nb = sum(1 for s in sizes if prev <= s < b)
#             print(f"    [{prev:>5},{b:>5}): {nb:>3}个簇  {sum(s for s in sizes if prev <= s < b):>6}张")
#             prev = b
#         nb = sum(1 for s in sizes if s >= 1000)
#         print(f"    [>=1000)      : {nb:>3}个簇")

#         # ---- 1. 噪声点到最近簇心距离（判断噪声是"误伤近邻"还是"真孤立"）----
#         cluster_ids = sorted([c for c in np.unique(labels) if c != -1])
#         if cluster_ids and n_noise > 0:
#             cents = np.vstack([lowdim[labels == c].mean(axis=0) for c in cluster_ids])   # (K,D)
#             noise_pts = lowdim[labels == -1]
#             d = np.linalg.norm(noise_pts[:, None, :] - cents[None, :, :], axis=2)       # (N,K)
#             min_d = d.min(axis=1)
#             nearest = np.array(cluster_ids)[d.argmin(axis=1)]
#             print(f"噪声→最近簇心: 中位 {np.median(min_d):.3f} | "
#                 f"25% {np.percentile(min_d,25):.3f} | 75% {np.percentile(min_d,75):.3f} | "
#                 f"90% {np.percentile(min_d,90):.3f}")
#             for thr in (1.0, 2.0, 3.0):
#                 print(f"    距最近簇心<{thr} 的噪声: {int((min_d<thr).sum()):>5}张  ({(min_d<thr).mean():.1%})")
#             nearest_sizes = np.array([cnt.get(int(c),0) for c in nearest])
#             m = (min_d < 2.0) & (nearest_sizes < 100)
#             print(f"    [接近小簇(<100张)且距簇心<2] 的噪声: {int(m.sum())}张  ← 这类最可能被降门槛/合并救回")
#         else:
#             print("(没有簇 或 没有噪声)")

#         # ---- 2. 簇持久度（判断簇是"真实"还是"密度抖动切出"）----
#         if hasattr(cluster_model, 'cluster_persistence_') and getattr(cluster_model, 'cluster_persistence_', None) is not None:
#             pers = np.asarray(cluster_model.cluster_persistence_)
#             print(f"簇持久度    : 中位 {np.median(pers):.3f} | 最小 {pers.min():.3f} | 最大 {pers.max():.3f}")
#             lp = [(int(c), float(p), int(cnt.get(int(c),0))) for c, p in zip(cluster_ids, pers) if p < 0.5]
#             print(f"    持久度<0.5 的簇(疑似抖动切出): {len(lp)}个")
#             for c, p, s in sorted(lp, key=lambda x: x[1])[:10]:
#                 print(f"        簇{c:>4} 持久度{p:.3f} 大小{s}")

#         # ---- 3. UMAP嵌入质量（90/10分位距离比，验证高维诅咒）----
#         rng = np.random.RandomState(0)
#         si = rng.choice(len(lowdim), min(2000, len(lowdim)), replace=False)
#         D = pdist(lowdim[si])
#         r = np.percentile(D, 90) / max(np.percentile(D, 10), 1e-9)
#         print(f"UMAP嵌入({n_components}维)两两距离: 中位 {np.median(D):.3f} | "
#             f"90/10分位比 {r:.2f} (越接近1=距离越均匀=越难聚类)")

#         # ---- 4. 金丝雀关键词检查（把你要盯的图名字/路径片段填进列表）----
#         KEYWORDS = []   # ← 例：["二维码", "侄女", "手办"]；留空则跳过
#         for kw in KEYWORDS:
#             hit = [i for i, p in enumerate(pathlist) if kw in str(p)]
#             if not hit:
#                 print(f"关键词 '{kw}': 未找到")
#                 continue
#             cl = Counter(labels[hit].tolist())
#             print(f"关键词 '{kw}': {len(hit)}张 -> 标签分布 {dict(cl)}")
#             for c, n_ in cl.most_common(5):
#                 if c == -1:
#                     print(f"    噪声 {n_}张")
#                 else:
#                     ex = [str(pathlist[i]) for i in np.where(labels == c)[0][:3]]
#                     print(f"    簇{c} (本关键词{n_}张/簇总{cnt.get(int(c),0)}张) 例:{ex}")

#         # ---- 5. 大簇 / 噪声的示例路径（肉眼确认）----
#         print("\nTop10 大簇示例:")
#         for c in sorted(cluster_ids, key=lambda c: -cnt.get(int(c),0))[:10]:
#             ex = [str(pathlist[i]) for i in np.where(labels == c)[0][:3]]
#             print(f"    簇{c:>4} (大小{cnt.get(int(c),0):>5}) : {ex}")
#         print("\n噪声样本(前15):")
#         for i in np.where(labels == -1)[0][:15]:
#             print("    ", pathlist[i])
#         print("="*70)
#         # ==================== 诊断结束 ====================



#         progress_callback(95, "Saving results")
#         #joblib.dump(reducer_model,UMAP_MODEL_PATH)
        
#         joblib.dump(cluster_model, HDBSCAN_MODEL_PATH)
        
#         db_manager.save_labels(hashlist,labels)
#         db_manager.update_run_id(hashlist,fit_run=True)
#         time=db_manager.updata_run_time()
#         return labels,time

def get_last_label():
    paths,labels=db_manager.get_last_run()
    time=db_manager.get_run_time()
    labels=np.array(labels)
    return paths,labels,time




KINDS = ("cluster", "search")
from io import BytesIO
from PIL import Image
import hashlib 
def decode_bytes(raw, side=256):
    im = Image.open(BytesIO(raw))
    im.draft("RGB", (side, side))      # ✓ 对 BytesIO 一样生效
    return im.convert("RGB")
def batches(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]
def missing_rows(feats, n):
    """feats 为 None 或 0 列 → 全部缺失"""
    if feats is None or feats.shape[1] == 0:
        return list(range(n))
    return [i for i in range(n) if np.isnan(feats[i, 0])]

BATCH = 64
def run_indexing(paths,progress_callback=None,cancel_callback=None):
    progress = progress_callback or (lambda *a: None)
    cancel   = cancel_callback   or (lambda: False)

    n = len(paths)
    if n == 0:
        return None

    hashes = db_manager.get_hashlist_from_paths(paths)     # 长度 n，缺的是 None

    # ───── 阶段 A：有 hash 的 ─────
    known = [i for i in range(n) if hashes[i] is not None]
    if known:
        hs_known = [hashes[i] for i in known]
        F = {k: db_manager.get_feature(hs_known, k) for k in KINDS}

        miss_j = set()
        for k in KINDS:
            miss_j.update(missing_rows(F[k], len(known)))
        need = [known[j] for j in sorted(miss_j)]

        n_b = (len(need) + BATCH - 1) // BATCH
        for b in range(n_b):
            if cancel():
                progress(100, "Canceled"); return None
            chunk = need[b * BATCH:(b + 1) * BATCH]

            images = []
            for i in chunk:
                try:
                    images.append(feature_extractor.load_image_small(paths[i]))
                except Exception:
                    images.append(None)
            good = [j for j, im in enumerate(images) if im is not None]

            for kind in KINDS:
                if not good:
                    continue
                vecs = extractor.image_features(
                    [images[j] for j in good], which=(kind,))[kind]
                db_manager.save_feature(
                    [hashes[chunk[j]] for j in good], vecs, kind)

            progress(5 + 45 * (b + 1) // n_b, f"Features {(b+1)*BATCH}/{len(need)}")

    # ───── 阶段 B：没 hash 的 ─────
    no_hash = [i for i in range(n) if hashes[i] is None]
    n_b = (len(no_hash) + BATCH - 1) // BATCH

    for b in range(n_b):
        if cancel():
            progress(100, "Canceled"); return None
        chunk = no_hash[b * BATCH:(b + 1) * BATCH]

        hs, imgs = [], []
        for i in chunk:
            try:
                with open(paths[i], "rb") as f:
                    raw = f.read()                    # 唯一一次读盘
                hs.append(hashlib.sha256(raw).hexdigest())
                imgs.append(decode_bytes(raw))        # 同一份 bytes
            except OSError:
                hs.append(None)
                imgs.append(None)

        ok = [j for j, h in enumerate(hs) if h is not None]
        if ok:
            db_manager.link([paths[chunk[j]] for j in ok], [hs[j] for j in ok])
            for j in ok:
                hashes[chunk[j]] = hs[j]

            images = [imgs[j] for j in ok]            # 与 ok 对齐

            for kind in KINDS:
                got  = db_manager.get_feature([hs[j] for j in ok], kind)
                miss = missing_rows(got, len(ok))
                if not miss:
                    continue
                vecs = extractor.image_features(
                    [images[x] for x in miss], which=(kind,))[kind]
                db_manager.save_feature([hs[ok[x]] for x in miss], vecs, kind)

        progress(50 + 50 * (b + 1) // max(1, n_b), "Hashing & extracting")

    return hashes,{k: db_manager.get_feature(hashes, k) for k in KINDS}

def run_clustering( paths,force=False,progress_callback=None, cancel_callback=None):
    progress = progress_callback or (lambda *a: None)
    cancel   = cancel_callback   or (lambda: False)
    BATCH = 64
    res = run_indexing(paths, progress, cancel)
    if res is None:
        return None, None
    hashes, feats = res
    X = feats["cluster"]
    if X is None or X.shape[1] == 0:
        progress(100, "No features")
        return None, None
    ok = ~np.isnan(X).any(axis=1)

    if sum(ok) <= 10:
            progress(0,"Too few images to cluster")
            return None, None
    h_ok = [h for h, k in zip(hashes, ok) if k]
    X_ok = X[ok]
    uniq_hashes, first = np.unique(h_ok, return_index=True)
    Xu = X_ok[first]

    n = len(Xu)

    n_components=16
    n_neighbors = max(15, min(150, int(n ** 0.5)))
    min_dist=0.0
    min_cluster_size = max(5, min(200, int(n ** 0.4)))    # 12k -> 110, 1.2k -> 35
    min_samples =  max(1, int(n / 3000))


    #  progress(5, "Computing image hashes")
   
    progress(75, "Performing UMAP dimensionality reduction")
    lowdim, _ = dim_reducer.UMAP_reduce_dim(
            Xu, n_components=10, n_neighbors=30, min_dist=0.0
        )
    progress(90, "Clustering with HDBSCAN")
    labels_u, model = cluster.HDBSCAN_cluster(
        lowdim, min_cluster_size=min_cluster_size,
        min_samples=min_samples, cluster_selection_epsilon=0)

    label_of = dict(zip(uniq_hashes, labels_u))
    labels = np.array([label_of.get(h, -2) for h in hashes], dtype=np.int32)

    progress(95, "Saving results")
    db_manager.save_labels(hashes,labels,fit_run=True)

    time=db_manager.update_run_time()
    return labels,time
_search = {"hashes": None, "M": None}

def analyze(paths, progress_callback=None, cancel_callback=None):
    progress = progress_callback or (lambda *a: None)
    _search["M"] = None
    db_manager.init_db()          # 空库第一次运行时建表
    db_manager.sync_files(paths)  # 新文件入池；变了的把 hash 置空
    return run_clustering(paths, progress_callback=progress,
                          cancel_callback=cancel_callback)
def sync_files_to_db(paths,progress_callback=None,cancel_callback=None):
    db_manager.prune_files()
    db_manager.sync_files(paths)

def initialize_database():
    db_manager.init_db()


def _search_matrix():
    if _search["hashes"] is None or _search["M"] is None:
        _search["hashes"], _search["M"] = db_manager.get_all_search_feature()
    return _search["hashes"], _search["M"]

def get_text_similarity(text, k=60, min_score=0.2):
    pathlist= np.asarray(pathlist)
    feature_extractor.set_model_processor(CLIPMODEL_NAME,CLIPPROCESSOR_NAME)
    img_features=db_manager.get_feature(pathlist)
    print(img_features.shape,"||",img_features[0,0])
    no_feature=np.isnan(img_features[:,0])
    print(no_feature.sum())
    img_features[no_feature] = feature_extractor.extract_clip_features(pathlist[no_feature])
    img_features = img_features / np.linalg.norm(img_features, axis=1, keepdims=True)
    text_feature = feature_extractor.extract_text_clip_feature(text)
    text_feature = text_feature / np.linalg.norm(text_feature, axis=1,keepdims=True)
    print("imge shape:",img_features.shape)
    print("text shape:",text_feature.shape)
    return np.dot(img_features,text_feature)


def search_by_text(text, k=60, min_score=0.2):
    hashes, M = _search_matrix()
    q = extractor.text_feature(text)
    s = M @ q
    idx = np.argpartition(-s, k)[:k]
    idx = idx[np.argsort(-s[idx])]
    return [(hashes[i], float(s[i])) for i in idx if s[i] >= min_score]

def hash_to_path(hashes):
    return db_manager.get_paths_by_hashs(hashes)