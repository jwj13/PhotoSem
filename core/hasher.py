import hashlib

def get_exact_hash(file_path: str) -> str:
    """
    计算文件的 SHA-256 精确哈希（分块读取，防内存溢出）
    """
    sha256 = hashlib.sha256()

    with open(file_path, 'rb') as f:

        for chunk in iter(lambda: f.read(1024*512), b''):
            sha256.update(chunk)

    return sha256.hexdigest()