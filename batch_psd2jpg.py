from pds4_tools import pds4_read
import matplotlib.pyplot as plt
import matplotlib
import numpy as np
from PIL import Image
from skimage import exposure
from skimage import data, img_as_float
import colour
from colour_demosaicing import (
    demosaicing_CFA_Bayer_bilinear,
    demosaicing_CFA_Bayer_Malvar2004,
    demosaicing_CFA_Bayer_Menon2007,
    mosaicing_CFA_Bayer)
import os
import glob
from tqdm import tqdm
from skimage.transform import resize

cctf_encoding = colour.cctf_encoding
_ = colour.utilities.filter_warnings()

def export_img(name, img):
    pil_img = Image.fromarray(np.uint8(img*255))
    pil_img.save(name)

def read_pds(path):
    data = pds4_read(path, quiet=True)
    img = np.array(data[0].data)
    img = img_as_float(img)
    return img

def debayer_img(img, CFA='RGGB'):
    # Menon2007 yields better edges than bilinear
    debayered = cctf_encoding(demosaicing_CFA_Bayer_bilinear(img, CFA))
    return debayered

def stretch_img(img):
    p2, p98 = np.percentile(img, (2, 98))
    img = exposure.rescale_intensity(img, in_range=(p2, p98))
    return img

def downsample_img(img, scale_factor=4):
    """
    将图像下采样到原来的1/scale_factor
    """
    h, w = img.shape[:2]
    new_h, new_w = h // scale_factor, w // scale_factor
    downsampled = resize(img, (new_h, new_w), anti_aliasing=True, preserve_range=True)
    return downsampled

def process_2bl_files():
    # 创建输出文件夹
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # 查找所有2BL文件
    data_dir = "data"
    pattern = os.path.join(data_dir, "*.2BL")
    files = glob.glob(pattern)
    
    print(f"找到 {len(files)} 个2BL文件")
    
    for file_path in tqdm(files):
        try:
            # print(f"处理文件: {file_path}")
            
            # 读取PDS文件
            img = read_pds(file_path)
            # print(f"图像形状: {img.shape}")
            
            # 去马赛克
            debayered = debayer_img(img)
            
            # 拉伸对比度
            final = stretch_img(debayered)
            
            # 下采样到原来的1/4
            final = downsample_img(final, scale_factor=4)
            
            # 生成输出文件名
            base_name = os.path.basename(file_path)
            output_name = os.path.splitext(base_name)[0] + ".jpg"
            output_path = os.path.join(output_dir, output_name)
            
            # 保存图像
            export_img(output_path, final)
            # print(f"已保存: {output_path}")
            
        except Exception as e:
            print(f"处理文件 {file_path} 时出错: {str(e)}")
            continue

if __name__ == "__main__":
    process_2bl_files()
