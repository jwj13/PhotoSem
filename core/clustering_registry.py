import numpy as np
from core import dim_reducer
from core import cluster 
from core import db_manager
from core import feature_extractor


def cluster_feat_UMAP_HDBSCAN( hashes, feats, Params=None,progress_callback=None, cancel_callback=None):
    progress = progress_callback or (lambda *a: None)
    cancel   = cancel_callback   or (lambda: False)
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

def clip_coarse_dino_fine(hashes, feats, Params=None,progress_callback=None, cancel_callback=None): #semantic and visual clustering
    progress = progress_callback or (lambda *a: None)
    cancel   = cancel_callback   or (lambda: False)
    D=feats["cluster"]
    C=feats["search"]
    if D is None or D.shape[1] == 0 or C is None or C.shape[1] == 0:
        progress(100, "No features")
        return None, None
    ok = ~(np.isnan(D).any(axis=1) | np.isnan(C).any(axis=1))
    if sum(ok) <= 10:
        progress(0,"Too few images to cluster")
        return None, None
    h_ok = [h for h, k in zip(hashes, ok) if k]
    D_ok = D[ok]
    C_ok = C[ok]
    uniq_hashes, first = np.unique(h_ok, return_index=True)
    Du = D_ok[first]
    Cu = C_ok[first]
    n = len(Du)
    from core.category_prompts import CATEGORY_PROMPTS
    prompts = CATEGORY_PROMPTS
    prompts = [(k, v[0]) for k, v in prompts.items() if v]
    feature_engine = feature_extractor.FeatureEngine()
    text_features = feature_engine.text_features([v for k, v in prompts])
    text_features = text_features / (np.linalg.norm(text_features, axis=1, keepdims=True) + 1e-12)
    category_scores = Cu @ text_features.T
    print("Category scores shape:", category_scores.shape)
    other_category=category_scores.all(axis=1)<0.25
    category_labels = np.argmax(category_scores, axis=1)
    category_labels[other_category] = len(prompts)  # Assign a label for "other" category
    uniq_categories = len(prompts) + 1  # Including "other" category

    label_index = 0
    labels_u = np.full(len(uniq_hashes), -2, dtype=np.int32)  # Initialize all labels to -2 (unlabeled)
    for category in range(uniq_categories):
        category_mask = category_labels == category
        if np.sum(category_mask) < 10:
            labels_u[category_mask] = label_index  # Assign a unique label for small categories
            label_index += 1
            continue 
        Du_category = Du[category_mask]
        #u_h_category = uniq_hashes[category_mask]
        lowdim, _ = dim_reducer.UMAP_reduce_dim(
            Du_category, n_components=10, n_neighbors=30, min_dist=0.0
        )
        cate_labels, model = cluster.HDBSCAN_cluster(
            lowdim, min_cluster_size=max(5, min(200, int(len(Du_category) ** 0.4))),
            min_samples=max(1, int(len(Du_category) / 3000)), cluster_selection_epsilon=0)

        idx = np.flatnonzero(category_mask)
        local = cate_labels

        labels_u[idx[local < 0]] = -1

        cluster_mask = local >= 0
        if cluster_mask.any():
            labels_u[idx[cluster_mask]] = local[cluster_mask] + label_index
            label_index += int(local.max()) + 1
        # labels_u[category_mask][cate_labels>=0] = cate_labels[cate_labels>=0] + label_index
        # label_index += np.max(cate_labels) + 1
        # labels_u[category_mask][cate_labels<0] = -1  # Assign -1 for noise points
    label_of = dict(zip(uniq_hashes, labels_u))
    labels = np.array([label_of.get(h, -2) for h in hashes], dtype=np.int32)
    db_manager.save_labels(hashes, labels, fit_run=True)
    return labels, db_manager.update_run_time()

METHODS = {
    "cluster_feat_UMAP_HDBSCAN": cluster_feat_UMAP_HDBSCAN,
    "clip_coarse_dino_fine": clip_coarse_dino_fine,
}