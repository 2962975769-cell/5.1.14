import os
import hashlib
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from PIL import Image
import numpy as np

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("警告: OpenCV未安装，计算机视觉功能将不可用")

try:
    from skimage.feature import hog
    from skimage import exposure
    SKIMAGE_AVAILABLE = True
except ImportError:
    SKIMAGE_AVAILABLE = False


class MedicineRecognizer:
    """药品识别器类，用于识别无标签或标签模糊的药品"""
    
    def __init__(self, db_manager=None):
        """初始化药品识别器"""
        self.db_manager = db_manager
        self.known_medicines = []  # 存储已知药品的特征
        
        # 特征提取器
        if CV2_AVAILABLE:
            self.sift = cv2.SIFT_create()
            self.flann = cv2.FlannBasedMatcher(
                dict(algorithm=1, trees=5),
                dict(checks=50)
            )
    
    def is_available(self) -> bool:
        """检查CV功能是否可用"""
        return CV2_AVAILABLE
    
    def compute_image_hash(self, image_path: str) -> str:
        """计算图片的感知哈希（用于快速查找相似图片）"""
        try:
            img = Image.open(image_path)
            # 调整大小并灰度化
            img = img.resize((8, 8), Image.Resampling.LANCZOS).convert('L')
            # 计算平均灰度
            pixels = list(img.getdata())
            avg = sum(pixels) / len(pixels)
            # 计算哈希
            bits = ''.join('1' if p > avg else '0' for p in pixels)
            # 转换为十六进制
            hex_hash = '{:016x}'.format(int(bits, 2))
            return hex_hash
        except Exception as e:
            print(f"计算图片哈希失败: {e}")
            return ""
    
    def compute_color_histogram(self, image_path: str, bins: Tuple[int, int, int] = (8, 8, 8)) -> Optional[List[float]]:
        """计算颜色直方图特征"""
        if not CV2_AVAILABLE:
            return None
        
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None
            
            # 转换到HSV颜色空间
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            # 计算直方图
            hist = cv2.calcHist([hsv], [0, 1, 2], None, bins, [0, 180, 0, 256, 0, 256])
            # 归一化
            cv2.normalize(hist, hist)
            # 展平为一维数组
            return hist.flatten().tolist()
        except Exception as e:
            print(f"计算颜色直方图失败: {e}")
            return None
    
    def compute_sift_features(self, image_path: str) -> Optional[Dict]:
        """计算SIFT特征点和描述符"""
        if not CV2_AVAILABLE:
            return None
        
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return None
            
            # 检测SIFT特征
            keypoints, descriptors = self.sift.detectAndCompute(img, None)
            
            if descriptors is None:
                return None
            
            # 转换为可序列化的格式
            keypoints_list = []
            for kp in keypoints[:50]:  # 只保存前50个关键点
                keypoints_list.append({
                    'pt': (kp.pt[0], kp.pt[1]),
                    'size': kp.size,
                    'angle': kp.angle,
                    'response': kp.response,
                    'octave': kp.octave,
                    'class_id': kp.class_id
                })
            
            return {
                'keypoints': keypoints_list,
                'descriptors': descriptors.tolist() if descriptors is not None else None
            }
        except Exception as e:
            print(f"计算SIFT特征失败: {e}")
            return None
    
    def compute_hog_features(self, image_path: str) -> Optional[List[float]]:
        """计算HOG（方向梯度直方图）特征"""
        if not SKIMAGE_AVAILABLE:
            return None
        
        try:
            from skimage.transform import resize
            
            img = Image.open(image_path).convert('L')
            img_array = np.array(img)
            
            # 调整大小
            img_resized = resize(img_array, (128, 64))
            
            # 计算HOG特征
            features = hog(img_resized, orientations=9, pixels_per_cell=(8, 8),
                          cells_per_block=(2, 2), block_norm='L2-Hys',
                          visualize=False, transform_sqrt=True)
            
            return features.tolist()
        except Exception as e:
            print(f"计算HOG特征失败: {e}")
            return None
    
    def extract_all_features(self, image_path: str) -> Dict:
        """提取图片的所有特征"""
        features = {
            'image_path': image_path,
            'phash': self.compute_image_hash(image_path),
            'color_histogram': self.compute_color_histogram(image_path),
            'sift': self.compute_sift_features(image_path),
            'hog': self.compute_hog_features(image_path)
        }
        return features
    
    def compare_color_histograms(self, hist1: List[float], hist2: List[float]) -> float:
        """比较两个颜色直方图的相似度（使用巴氏距离）"""
        if not CV2_AVAILABLE or hist1 is None or hist2 is None:
            return 0.0
        
        try:
            hist1_np = np.array(hist1, dtype=np.float32)
            hist2_np = np.array(hist2, dtype=np.float32)
            
            # 计算巴氏距离（越小越相似）
            bhattacharyya = cv2.compareHist(
                hist1_np.reshape(8, 8, 8),
                hist2_np.reshape(8, 8, 8),
                cv2.HISTCMP_BHATTACHARYYA
            )
            
            # 转换为相似度（1 - 距离）
            similarity = max(0.0, 1.0 - bhattacharyya)
            return similarity
        except Exception as e:
            print(f"比较直方图失败: {e}")
            return 0.0
    
    def compare_phash(self, hash1: str, hash2: str) -> float:
        """比较两个感知哈希的相似度"""
        if not hash1 or not hash2:
            return 0.0
        
        try:
            # 转换为二进制
            bin1 = bin(int(hash1, 16))[2:].zfill(64)
            bin2 = bin(int(hash2, 16))[2:].zfill(64)
            
            # 计算汉明距离
            hamming_distance = sum(c1 != c2 for c1, c2 in zip(bin1, bin2))
            
            # 转换为相似度
            similarity = 1.0 - (hamming_distance / 64.0)
            return similarity
        except Exception as e:
            print(f"比较哈希失败: {e}")
            return 0.0
    
    def compare_sift_features(self, sift1: Dict, sift2: Dict) -> float:
        """比较两个SIFT特征的相似度"""
        if not CV2_AVAILABLE or sift1 is None or sift2 is None:
            return 0.0
        
        try:
            desc1 = sift1.get('descriptors')
            desc2 = sift2.get('descriptors')
            
            if desc1 is None or desc2 is None:
                return 0.0
            
            desc1_np = np.array(desc1, dtype=np.float32)
            desc2_np = np.array(desc2, dtype=np.float32)
            
            if len(desc1_np) < 2 or len(desc2_np) < 2:
                return 0.0
            
            # 使用FLANN匹配
            matches = self.flann.knnMatch(desc1_np, desc2_np, k=2)
            
            # 应用Lowe's比率测试
            good_matches = []
            for m, n in matches:
                if m.distance < 0.7 * n.distance:
                    good_matches.append(m)
            
            # 计算相似度
            if len(matches) == 0:
                return 0.0
            
            similarity = len(good_matches) / len(matches)
            return similarity
        except Exception as e:
            print(f"比较SIFT特征失败: {e}")
            return 0.0
    
    def compare_hog_features(self, hog1: List[float], hog2: List[float]) -> float:
        """比较两个HOG特征的相似度（余弦相似度）"""
        if hog1 is None or hog2 is None:
            return 0.0
        
        try:
            hog1_np = np.array(hog1)
            hog2_np = np.array(hog2)
            
            # 计算余弦相似度
            dot_product = np.dot(hog1_np, hog2_np)
            norm1 = np.linalg.norm(hog1_np)
            norm2 = np.linalg.norm(hog2_np)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            cosine_similarity = dot_product / (norm1 * norm2)
            # 归一化到[0, 1]
            return (cosine_similarity + 1) / 2
        except Exception as e:
            print(f"比较HOG特征失败: {e}")
            return 0.0
    
    def compute_overall_similarity(self, features1: Dict, features2: Dict) -> float:
        """计算总体相似度（综合多个特征）"""
        scores = []
        weights = []
        
        # 颜色直方图相似度（权重0.3）
        color_sim = self.compare_color_histograms(
            features1.get('color_histogram'),
            features2.get('color_histogram')
        )
        if color_sim > 0:
            scores.append(color_sim)
            weights.append(0.3)
        
        # 感知哈希相似度（权重0.2）
        phash_sim = self.compare_phash(
            features1.get('phash'),
            features2.get('phash')
        )
        if phash_sim > 0:
            scores.append(phash_sim)
            weights.append(0.2)
        
        # SIFT特征相似度（权重0.4）
        sift_sim = self.compare_sift_features(
            features1.get('sift'),
            features2.get('sift')
        )
        if sift_sim > 0:
            scores.append(sift_sim)
            weights.append(0.4)
        
        # HOG特征相似度（权重0.1）
        hog_sim = self.compare_hog_features(
            features1.get('hog'),
            features2.get('hog')
        )
        if hog_sim > 0:
            scores.append(hog_sim)
            weights.append(0.1)
        
        if not scores:
            return 0.0
        
        # 归一化权重并计算加权平均
        total_weight = sum(weights)
        if total_weight == 0:
            return sum(scores) / len(scores)
        
        weighted_sum = sum(s * (w / total_weight) for s, w in zip(scores, weights))
        return weighted_sum
    
    def register_medicine_image(self, medicine_id: int, image_path: str) -> bool:
        """注册药品图片到识别库"""
        if not CV2_AVAILABLE:
            print("OpenCV未安装，无法注册药品图片")
            return False
        
        try:
            # 提取特征
            features = self.extract_all_features(image_path)
            
            # 计算图片哈希
            image_hash = features.get('phash', '')
            
            # 准备数据库数据
            image_data = {
                'medicine_id': medicine_id,
                'image_path': image_path,
                'image_hash': image_hash,
                'features': features
            }
            
            # 保存到数据库
            if self.db_manager:
                result = self.db_manager.add_medicine_image(image_data)
                return result > 0
            
            # 如果没有数据库，保存到内存
            self.known_medicines.append({
                'medicine_id': medicine_id,
                'image_path': image_path,
                'features': features
            })
            
            return True
        except Exception as e:
            print(f"注册药品图片失败: {e}")
            return False
    
    def recognize_medicine(self, image_path: str, threshold: float = 0.5) -> List[Dict]:
        """识别药品，返回匹配的药品列表"""
        if not CV2_AVAILABLE:
            return []
        
        try:
            # 提取待识别图片的特征
            query_features = self.extract_all_features(image_path)
            
            # 获取所有已知药品图片
            known_images = []
            if self.db_manager:
                known_images = self.db_manager.get_all_medicine_images()
            else:
                known_images = self.known_medicines
            
            if not known_images:
                return []
            
            # 计算与每个已知图片的相似度
            matches = []
            for known in known_images:
                known_features = known.get('features', {})
                
                # 从数据库加载的特征可能是JSON字符串
                if isinstance(known_features, str):
                    try:
                        known_features = json.loads(known_features)
                    except:
                        continue
                
                # 计算相似度
                similarity = self.compute_overall_similarity(query_features, known_features)
                
                if similarity >= threshold:
                    # 获取药品信息
                    medicine_info = None
                    if self.db_manager and known.get('medicine_id'):
                        medicine_info = self.db_manager.get_medicine(known['medicine_id'])
                    
                    matches.append({
                        'medicine_id': known.get('medicine_id'),
                        'medicine_info': medicine_info,
                        'image_path': known.get('image_path'),
                        'similarity': similarity,
                        'similarity_percent': round(similarity * 100, 1)
                    })
            
            # 按相似度排序
            matches.sort(key=lambda x: x['similarity'], reverse=True)
            
            return matches
            
        except Exception as e:
            print(f"识别药品失败: {e}")
            return []
    
    def load_known_medicines_from_db(self):
        """从数据库加载已知药品特征"""
        if self.db_manager:
            self.known_medicines = self.db_manager.get_all_medicine_images()
