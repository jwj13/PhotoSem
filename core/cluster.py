import hdbscan
import numpy as np



def HDBSCAN_cluster(features_lowdim, min_cluster_size=10,min_samples=10,cluster_selection_epsilon=0) -> np.ndarray:
    """HDBSCAN 聚类，返回标签数组"""
    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=int(min_cluster_size),           # 一个簇至少有多少个点
        min_samples=int(min_samples),              # 默认等于 min_cluster_size
        metric='euclidean',            # 进入 HDBSCAN 前特征最好已归一化
        cluster_selection_method='eom', # 'eom'（默认）或 'leaf'
        cluster_selection_epsilon=cluster_selection_epsilon,

    )

    labels = clusterer.fit_predict(features_lowdim)
    

    # n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    
    return labels,clusterer