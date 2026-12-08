from transformers import AutoConfig
import os
def get_model_dim(model_name: str) -> int:
    try:
        config = AutoConfig.from_pretrained(model_name)
        # CLIP 模型一般叫 projection_dim，BERT/ViT 一般叫 hidden_size
        if hasattr(config, 'projection_dim'):
            return config.projection_dim
        elif hasattr(config, 'hidden_size'):
            return config.hidden_size
        else:
            raise ValueError("无法从配置中识别特征维度")
    except Exception as e:
        print(f"读取配置失败: {e}")
        return 512  # 兜底值

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff', '.gif'}
def load_image_paths(folder,path_list):
    """返回文件夹中所有图片的路径列表（过滤扩展名）"""
    if os.path.isfile(folder):
        if folder not in path_list:
            path_list.append(os.path.normpath(folder))
        return
    if not (os.path.exists(folder) and os.path.isdir(folder)):
        return
    if os.path.exists(folder) and os.path.isdir(folder):
        for item in os.listdir(folder):
            full=os.path.normpath(os.path.join(folder,item))
            if not os.path.isfile(full):
                continue
            ext = os.path.splitext(item)[1].lower()
            if ext in IMAGE_EXTENSIONS and item not in path_list:
                path_list.append(full)

from datetime import datetime, timezone
from babel.dates import format_datetime

def timeFormat(time,language)->str:
    # 存储时是 ISO 字符串，解析回 datetime
    dt = datetime.fromisoformat(time)

    # 关键：astimezone() 不带参数 → 转成"当前系统本地时区"
    # 这就是"现场获取时区"，不依赖存储时的时区
    dt = dt.astimezone()

    # 按语言格式化
    return format_datetime(dt, "yyyy年M月d日 EEEE HH:mm", locale=language)
    

    


