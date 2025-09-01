#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CE5 PCAM 文件下载脚本
从 ce5_gras_pcam_files.txt 读取文件名，生成下载链接并下载文件到 data/ 文件夹
下载完成后自动转换为JPG格式
"""

import os
import re
import requests
from urllib.parse import urljoin
import time
from pathlib import Path
from tqdm import tqdm
import numpy as np
from pds4_tools import pds4_read
from skimage import exposure
from skimage.util import img_as_float
from colour_demosaicing import demosaicing_CFA_Bayer_Menon2007
import colour
from PIL import Image

# 设置colour库不显示警告
colour.utilities.filter_warnings()

def parse_filename(filename):
    """
    解析文件名，提取关键信息
    例如: CE5-L_GRAS_PCAML-I-001_SCI_N_20201201211011_20201201211011_0001_A.2B
    """
    # 使用正则表达式解析文件名
    pattern = r'CE5-L_GRAS_(PCAM[LR])-I-(\d+)_SCI_N_(\d{8})(\d{6})_(\d{8})(\d{6})_(\d{4})_A\.(2B|2BL)'
    match = re.match(pattern, filename.strip())
    
    if not match:
        return None
    
    pcam_type = match.group(1)  # PCAML 或 PCAMR
    sequence_num = match.group(2)  # 序号
    date1 = match.group(3)  # 第一个日期
    time1 = match.group(4)  # 第一个时间
    date2 = match.group(5)  # 第二个日期
    time2 = match.group(6)  # 第二个时间
    sequence_id = match.group(7)  # 序列ID
    file_ext = match.group(8)  # 文件扩展名
    
    return {
        'pcam_type': pcam_type,
        'sequence_num': sequence_num,
        'date1': date1,
        'time1': time1,
        'date2': date2,
        'time2': time2,
        'sequence_id': sequence_id,
        'file_ext': file_ext,
        'original_filename': filename.strip()
    }

def generate_download_url(file_info):
    """
    根据文件信息生成下载链接
    """
    base_url = "https://moon.bao.ac.cn/ce5web/cedownload/CE5ROLL/"
    
    # 构建URL路径
    pcam_folder = file_info['pcam_type']  # PCAML 或 PCAMR
    sequence_folder = f"{pcam_folder}-I-{file_info['sequence_num'].zfill(3)}"
    year_month = file_info['date1'][:6]  # 取前6位作为年月
    
    url_path = f"{pcam_folder}/{sequence_folder}/2B/{year_month}/"
    
    # 完整URL
    full_url = urljoin(base_url, url_path + file_info['original_filename'])
    
    return full_url

def generate_download_links(input_file, output_file):
    """
    生成所有文件的下载链接并保存到txt文件
    """
    print("正在生成下载链接...")
    
    # 读取文件名列表
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            filenames = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"读取文件失败: {e}")
        return False
    
    # 生成下载链接
    download_links = []
    valid_count = 0
    invalid_count = 0
    
    for filename in filenames:
        file_info = parse_filename(filename)
        if file_info:
            download_url = generate_download_url(file_info)
            download_links.append(f"{download_url}")
            valid_count += 1
        else:
            print(f"警告: 无法解析文件名 {filename}")
            invalid_count += 1
    
    # 保存下载链接到文件
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            # f.write("文件名\t下载链接\n")  # 添加表头
            for link in download_links:
                f.write(link + "\n")
        
        print(f"下载链接已保存到 {output_file}")
        print(f"有效文件: {valid_count}, 无效文件: {invalid_count}")
        return True
        
    except Exception as e:
        print(f"保存下载链接失败: {e}")
        return False

def download_file(url, local_path, pbar=None):
    """
    下载文件到指定路径
    """
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        # 确保目录存在
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        # 下载文件
        with open(local_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        if pbar:
            pbar.update(1)
        return True
        
    except requests.exceptions.RequestException:
        if pbar:
            pbar.update(1)
        return False

def read_pds(path):
    """读取PDS文件"""
    data = pds4_read(path, quiet=True)
    img = np.array(data[0].data)
    img = img_as_float(img)
    return img

def debayer_img(img, CFA='RGGB'):
    """去马赛克处理"""
    debayered = colour.cctf_encoding(demosaicing_CFA_Bayer_Menon2007(img, CFA))
    return debayered

def stretch_img(img):
    """图像拉伸处理"""
    p2, p98 = np.percentile(img, (2, 98))
    img = exposure.rescale_intensity(img, in_range=(p2, p98))
    return img

def convert_to_jpg(base_filename, data_dir, output_dir):
    """将2BL文件转换为JPG格式"""
    try:
        # 构建2BL文件路径
        bl_file_path = os.path.join(data_dir, base_filename.replace('.2B', '.2BL'))
        
        # 检查2BL文件是否存在
        if not os.path.exists(bl_file_path):
            return False
        
        # 读取PDS文件
        img = read_pds(bl_file_path)
        
        # 处理图像
        debayered = debayer_img(img)
        final = stretch_img(debayered)
        
        # 保存为JPG
        jpg_filename = base_filename.replace('.2B', '.jpg')
        jpg_path = os.path.join(output_dir, jpg_filename)
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 转换为PIL图像并保存
        pil_img = Image.fromarray(np.uint8(final * 255))
        pil_img.save(jpg_path)
        
        return True
        
    except Exception as e:
        print(f"转换失败 {base_filename}: {e}")
        return False

def download_from_links(links_file, data_dir):
    """
    从链接文件下载文件
    """
    print("开始下载文件...")
    
    # 读取下载链接
    try:
        with open(links_file, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"读取链接文件失败: {e}")
        return False
    
    # 跳过表头
    if lines and lines[0].startswith("文件名\t"):
        lines = lines[1:]
    
    # 解析链接
    download_tasks = []
    for line in lines:
        if '\t' in line:
            filename, url = line.split('\t', 1)
            download_tasks.append((filename.strip(), url.strip()))
    
    print(f"准备下载 {len(download_tasks)} 个文件")
    
    # 统计信息
    success_count = 0
    failed_count = 0
    skipped_count = 0
    
    # 使用tqdm显示下载进度
    with tqdm(total=len(download_tasks), desc="下载文件") as pbar:
        for filename, url in download_tasks:
            # 本地文件路径
            local_path = os.path.join(data_dir, filename)
            
            # 检查文件是否已存在
            if os.path.exists(local_path):
                skipped_count += 1
                pbar.update(1)
                continue
            
            # 下载文件
            if download_file(url, local_path, pbar):
                success_count += 1
            else:
                failed_count += 1
    
    print(f"下载完成 - 成功: {success_count}, 失败: {failed_count}, 跳过: {skipped_count}")
    return True

def main():
    """
    主函数
    """
    # 文件路径
    input_file = "ce5_gras_pcam_files.txt"
    links_file = "download_links.txt"
    data_dir = "data"
    output_dir = "output"
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误: 找不到输入文件 {input_file}")
        return
    
    # 创建目录
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    # 第一步：生成下载链接
    print("=== 第一步：生成下载链接 ===")
    if not generate_download_links(input_file, links_file):
        print("生成下载链接失败，程序退出")
        return
    
    # 第二步：下载文件
    print("\n=== 第二步：下载文件 ===")
    if not download_from_links(links_file, data_dir):
        print("下载文件失败，程序退出")
        return
    
    # 第三步：转换文件为JPG
    print("\n=== 第三步：转换文件为JPG格式 ===")
    
    # 读取原始文件名列表用于转换
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            filenames = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"读取文件失败: {e}")
        return
    
    # 获取所有2B文件的基础名称（用于转换）
    base_filenames = set()
    for filename in filenames:
        if filename.endswith('.2B'):
            base_filenames.add(filename)
    
    conversion_success = 0
    conversion_failed = 0
    
    with tqdm(total=len(base_filenames), desc="转换JPG") as pbar:
        for base_filename in base_filenames:
            # 检查对应的2B和2BL文件是否都存在
            b_file = os.path.join(data_dir, base_filename)
            bl_file = os.path.join(data_dir, base_filename.replace('.2B', '.2BL'))
            
            if os.path.exists(b_file) and os.path.exists(bl_file):
                if convert_to_jpg(base_filename, data_dir, output_dir):
                    conversion_success += 1
                else:
                    conversion_failed += 1
            else:
                conversion_failed += 1
            
            pbar.update(1)
    
    # 打印最终统计信息
    print(f"\n=== 任务完成! ===")
    print(f"转换 - 成功: {conversion_success}, 失败: {conversion_failed}")

if __name__ == "__main__":
    main()
