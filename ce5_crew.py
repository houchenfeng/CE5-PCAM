from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import re

def setup_driver():
    """设置Chrome浏览器驱动"""
    chrome_options = Options()
    # 建议先不使用无头模式，方便调试
    # chrome_options.add_argument('--headless')  
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def click_tabs_and_crawl():
    """点击标签页并爬取CE5文件"""
    driver = setup_driver()
    all_filenames = set()
    
    try:
        # 访问网页
        url = "https://moon.bao.ac.cn/ce5web/searchOrder_dataSearchData.search"
        print(f"正在访问: {url}")
        driver.get(url)
        
        # 等待页面完全加载
        print("等待页面加载...")
        time.sleep(2)
        
        # 点击嫦娥五号标签 - 使用更稳定的选择器
        print("正在点击嫦娥五号标签...")
        ce5_selectors = [
            "#starRow > form > ul > li:nth-child(9) > label",  # 直接点击label
            "#starRow > form > ul > li:nth-child(9)",          # 点击li元素
            "#starRow li:nth-child(9) label",                  # 简化版本
            "#starRow li:nth-child(9)",                        # 更简化版本
        ]
        
        ce5_clicked = False
        for i, selector in enumerate(ce5_selectors):
            try:
                ce5_element = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                driver.execute_script("arguments[0].scrollIntoView(true);", ce5_element)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", ce5_element)
                print(f"成功点击嫦娥五号标签 (选择器 {i+1})")
                ce5_clicked = True
                time.sleep(3)
                break
            except TimeoutException:
                continue
        
        if not ce5_clicked:
            print("无法点击嫦娥五号标签")
            return []
        
        # 点击全景相机标签 - 使用更稳定的选择器
        print("正在点击全景相机标签...")
        pcam_selectors = [
            "#cameraRow > form > ul > li:nth-child(2) > label",  # 直接点击label
            "#cameraRow > form > ul > li:nth-child(2)",          # 点击li元素
            "#cameraRow li:nth-child(2) label",                  # 简化版本
            "#cameraRow li:nth-child(2)",                        # 更简化版本
        ]
        
        pcam_clicked = False
        for i, selector in enumerate(pcam_selectors):
            try:
                pcam_element = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                driver.execute_script("arguments[0].scrollIntoView(true);", pcam_element)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", pcam_element)
                print(f"成功点击全景相机标签 (选择器 {i+1})")
                pcam_clicked = True
                time.sleep(5)
                break
            except TimeoutException:
                continue
        
        if not pcam_clicked:
            print("无法点击全景相机标签")
            return []
        
        # 等待搜索结果加载
        print("等待搜索结果加载...")
        time.sleep(2)
        
        # 开始爬取数据
        print("开始爬取文件名...")
        current_page = 1
        max_pages = 159
        
        while current_page <= max_pages:
            print(f"正在处理第 {current_page} 页...")
            
            # 等待页面内容加载
            time.sleep(2)
            
            # 获取页面源码并查找CE5-L_GRAS_PCAM文件
            page_source = driver.page_source
            
            # 更精确的正则表达式匹配文件名
            patterns = [
                r'CE5-L_GRAS_PCAM[A-Za-z0-9_\-\.]+\.[A-Za-z0-9]+',  # 带扩展名的文件
                r'CE5-L_GRAS_PCAM[A-Za-z0-9_\-\.]{10,}',             # 至少10个字符的匹配
            ]
            
            page_files = []
            for pattern in patterns:
                matches = re.findall(pattern, page_source)
                for match in matches:
                    # 过滤条件：长度大于15且不在集合中
                    if match not in all_filenames and len(match) > 15:
                        all_filenames.add(match)
                        page_files.append(match)
            
            print(f"第 {current_page} 页找到 {len(page_files)} 个新文件，总计 {len(all_filenames)} 个")
            
            # 如果找到文件，显示几个示例
            if page_files:
                print(f"示例文件: {page_files[:2]}")
            
            # 尝试跳转到下一页
            if current_page < max_pages:
                print(f"正在跳转到第 {current_page + 1} 页...")
                
                # 下一页按钮选择器（按优先级排序）
                next_selectors = [
                    "a[id^='button-'][data-qtip='Next Page']",  # 这个已经工作了
                    "#button-1151",                             # 原始ID
                    "a[data-qtip='Next Page']",                 # 通用的Next Page
                    ".x-tbar-page-next",                        # 类名选择器
                    "a.x-btn[data-qtip='Next Page']",          # 组合选择器
                ]
                
                next_clicked = False
                for i, selector in enumerate(next_selectors):
                    try:
                        next_button = WebDriverWait(driver, 8).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                        )
                        
                        # 检查按钮是否可用
                        if next_button.is_enabled():
                            driver.execute_script("arguments[0].scrollIntoView(true);", next_button)
                            time.sleep(1)
                            driver.execute_script("arguments[0].click();", next_button)
                            print(f"成功点击下一页按钮 (选择器 {i+1}: {selector})")
                            next_clicked = True
                            time.sleep(2)  # 等待页面加载
                            break
                        else:
                            print(f"下一页按钮已禁用 (选择器 {i+1})")
                            
                    except TimeoutException:
                        continue
                    except Exception as e:
                        print(f"选择器 {i+1} 出错: {str(e)}")
                        continue
                
                if not next_clicked:
                    print(f"无法跳转到第 {current_page + 1} 页")
                    
                    # 尝试检查是否已到最后一页
                    try:
                        # 查找页面信息，看是否显示了总页数
                        page_info = driver.find_elements(By.XPATH, "//*[contains(text(), '页') or contains(text(), 'Page')]")
                        for info in page_info:
                            text = info.text
                            if text and ('页' in text or 'Page' in text):
                                print(f"页面信息: {text}")
                    except:
                        pass
                    
                    print("停止爬取")
                    break
            
            current_page += 1
        
        print(f"\n爬取完成！总共找到 {len(all_filenames)} 个CE5-L_GRAS_PCAM文件")
        
    except Exception as e:
        print(f"爬取过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 保持浏览器打开一段时间，方便查看结果
        print("10秒后关闭浏览器...")
        time.sleep(10)
        driver.quit()
    
    return list(all_filenames)

def save_results(filenames):
    """保存结果到文件"""
    if filenames:
        # 去重并排序
        unique_filenames = sorted(list(set(filenames)))
        
        with open('ce5_gras_pcam_files.txt', 'w', encoding='utf-8') as f:
            for filename in unique_filenames:
                f.write(filename + '\n')
        
        print(f"文件名已保存到 ce5_gras_pcam_files.txt")
        
        # # 显示前10个文件名作为示例
        # print("\n前10个文件名示例:")
        # for i, filename in enumerate(unique_filenames[:10]):
        #     print(f"{i+1}. {filename}")
        
        # # 显示后10个文件名
        # if len(unique_filenames) > 10:
        #     print("\n后10个文件名示例:")
        #     for i, filename in enumerate(unique_filenames[-10:]):
        #         print(f"{len(unique_filenames)-9+i}. {filename}")
        
        # # 显示统计信息
        # print(f"\n统计信息:")
        # print(f"总文件数: {len(unique_filenames)}")
        
        # # 按文件扩展名统计
        # extensions = {}
        # for filename in unique_filenames:
        #     if '.' in filename:
        #         ext = filename.split('.')[-1].lower()
        #         extensions[ext] = extensions.get(ext, 0) + 1
        
        # if extensions:
        #     print("文件类型分布:")
        #     for ext, count in sorted(extensions.items()):
        #         print(f"  .{ext}: {count} 个文件")
        
        # # 保存详细统计
        # with open('ce5_statistics.txt', 'w', encoding='utf-8') as f:
        #     f.write(f"CE5-L_GRAS_PCAM文件统计\n")
        #     f.write(f"=" * 30 + "\n")
        #     f.write(f"爬取时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        #     f.write(f"总文件数: {len(unique_filenames)}\n\n")
        #     f.write("文件类型分布:\n")
        #     for ext, count in sorted(extensions.items()):
        #         f.write(f"  .{ext}: {count} 个文件\n")
        #     f.write(f"\n所有文件列表:\n")
        #     for i, filename in enumerate(unique_filenames, 1):
        #         f.write(f"{i:4d}. {filename}\n")
        
        # print("详细统计信息已保存到 ce5_statistics.txt")
        
    else:
        print("未找到任何文件")

if __name__ == "__main__":
    print("开始爬取CE5-L_GRAS_PCAM文件...")
    print("=" * 50)
    
    try:
        filenames = click_tabs_and_crawl()
        save_results(filenames)
        
    except Exception as e:
        print(f"程序执行失败: {str(e)}")
        print("请确保已安装Chrome浏览器和ChromeDriver")
        print("ChromeDriver下载地址: https://chromedriver.chromium.org/")