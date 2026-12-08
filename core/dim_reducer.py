

import numpy as np


def UMAP_reduce_dim(features, n_components=32,n_neighbors=150,min_dist=0.3) -> np.ndarray:
    """UMAP 降维"""
    import umap
    reducer = umap.UMAP(
        n_components=n_components,        # 降到几维。聚类前一般降到 10~50 维，2维只用于可视化
        n_neighbors=int(n_neighbors),        # 控制局部/全局结构（越小越局部，越大越全局）
        min_dist=min_dist,          # 允许点之间多紧密（越小簇越密）
        metric='cosine',       # 距离度量。CLIP特征常用 'cosine'
        random_state=42,       # 固定随机种子，可重复
        verbose=True
    )
    features = features / np.linalg.norm(features, axis=1, keepdims=True)
    features_lowdim=reducer.fit_transform(features)
    return features_lowdim,reducer

def PCA_reduce_dim(features,n_components=32):
    from sklearn.decomposition import PCA

    pca=PCA(n_components=n_components)
    features = features / np.linalg.norm(features, axis=1, keepdims=True)
    features_lowdim=pca.fit_transform(features)
    return features_lowdim,pca


    