import fitz  # PyMuPDF
from PIL import Image, ImageChops
import os
import argparse

def is_color_page(page, color_tolerance=15, color_area_ratio=0.005):
    """
    判断单页是否包含【大面积】彩色内容。
    color_tolerance: 色彩容差，过滤灰阶色差（如暖灰、冷灰背景）。
    color_area_ratio: 彩色像素占比阈值（默认 0.5%），用于忽略超链接、细线引用框等小面积色彩。
    """
    matrix = fitz.Matrix(0.25, 0.25)
    pix = page.get_pixmap(matrix=matrix, colorspace=fitz.csRGB)
    
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    r, g, b = img.split()
    
    # 评估通道分离度
    diff_rg = ImageChops.difference(r, g)
    diff_rb = ImageChops.difference(r, b)
    
    # 将差异大于 tolerance 的像素标记为 255 (白色)，否则为 0 (黑色)
    mask_rg = diff_rg.point(lambda p: 255 if p > color_tolerance else 0, mode="1")
    mask_rb = diff_rb.point(lambda p: 255 if p > color_tolerance else 0, mode="1")
    
    # 合并两个蒙版：只要有一个通道差异大，该像素即判定为真正的彩色像素
    color_mask = ImageChops.lighter(mask_rg.convert("L"), mask_rb.convert("L"))
    
    # 统计被判定为彩色的像素点数量
    colors = color_mask.getcolors()
    color_pixels = 0
    if colors:
        for count, value in colors:
            if value > 0:  # value 为 255 代表彩色像素
                color_pixels += count
                
    total_pixels = img.width * img.height
    actual_ratio = color_pixels / total_pixels
    
    # 只有当彩色面积超过阈值，才真正送入彩色打印流
    if actual_ratio > color_area_ratio:
        return True
    return False

def process_double_sided(src_doc, bw_doc, color_doc, guide_lines):
    color_sheets = 0
    bw_sheets = 0
    
    for i in range(0, src_doc.page_count, 2):
        front_idx = i
        back_idx = i + 1
        has_back = back_idx < src_doc.page_count
        
        sheet_num = (i // 2) + 1
        page_range_str = f"原书页码 {front_idx+1}-{back_idx+1 if has_back else front_idx+1}"

        front_is_color = is_color_page(src_doc[front_idx])
        back_is_color = is_color_page(src_doc[back_idx]) if has_back else False

        if front_is_color or back_is_color:
            color_doc.insert_pdf(src_doc, from_page=front_idx, to_page=back_idx if has_back else front_idx)
            color_sheets += 1
            guide_lines.append(f"[彩色堆] 取出 1 张 -> 物理第 {sheet_num} 张纸 ({page_range_str})")
            print(f"[纸张 {sheet_num}] ({page_range_str}) 路由至 -> 彩色队列")
        else:
            bw_doc.insert_pdf(src_doc, from_page=front_idx, to_page=back_idx if has_back else front_idx)
            bw_sheets += 1
            guide_lines.append(f"[黑白堆] 取出 1 张 -> 物理第 {sheet_num} 张纸 ({page_range_str})")
            print(f"[纸张 {sheet_num}] ({page_range_str}) 路由至 -> 黑白队列")
            
    return bw_sheets, color_sheets

def process_single_sided(src_doc, bw_doc, color_doc, guide_lines):
    color_sheets = 0
    bw_sheets = 0
    
    for i in range(src_doc.page_count):
        page = src_doc[i]
        page_num = i + 1
        
        if is_color_page(page):
            color_doc.insert_pdf(src_doc, from_page=i, to_page=i)
            color_sheets += 1
            guide_lines.append(f"第 {page_num:03d} 页 -> 从 [彩色堆] 拿 1 张")
            print(f"[原书第 {page_num} 页] 路由至 -> 彩色队列")
        else:
            bw_doc.insert_pdf(src_doc, from_page=i, to_page=i)
            bw_sheets += 1
            guide_lines.append(f"第 {page_num:03d} 页 -> 从 [黑白堆] 拿 1 张")
            print(f"[原书第 {page_num} 页] 路由至 -> 黑白队列")
            
    return bw_sheets, color_sheets

def process_pdf(input_path, is_single_sided):
    print(f"正在加载文档: {input_path}")
    print(f"当前模式: {'【单面】纯净抽取' if is_single_sided else '【双面】按物理纸张打包'}")
    print("-" * 40)
    
    file_dir, file_name = os.path.split(input_path)
    base_name, _ = os.path.splitext(file_name)
    
    prefix = "单面_" if is_single_sided else "双面_"
    bw_file = os.path.join(file_dir, f"{base_name}_{prefix}BW.pdf")
    color_file = os.path.join(file_dir, f"{base_name}_{prefix}Color.pdf")
    guide_file = os.path.join(file_dir, f"{base_name}_{prefix}拼装指南.txt")
    
    src_doc = fitz.open(input_path)
    bw_doc = fitz.open()
    color_doc = fitz.open()
    
    guide_title = "单面打印物理拼装指南" if is_single_sided else "双面打印物理拼装指南"
    guide_lines = [f"--- PDF {guide_title} ---", ""]
    
    if is_single_sided:
        bw_sheets, color_sheets = process_single_sided(src_doc, bw_doc, color_doc, guide_lines)
    else:
        bw_sheets, color_sheets = process_double_sided(src_doc, bw_doc, color_doc, guide_lines)
        
    bw_doc.save(bw_file)
    color_doc.save(color_file)
    
    with open(guide_file, "w", encoding="utf-8") as f:
        f.write("\n".join(guide_lines))
        
    src_doc.close()
    bw_doc.close()
    color_doc.close()
    
    print("-" * 40)
    print(f"流水线执行完毕。")
    print(f"已生成 黑白队列 ({bw_sheets} 张物理纸): {bw_file}")
    print(f"已生成 彩色队列 ({color_sheets} 张物理纸): {color_file}")
    print(f"已生成 拼装指南: {guide_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按页面色彩自动分离 PDF 的流水线工具")
    parser.add_argument("input_pdf", help="要处理的 PDF 文件路径（支持当前目录或绝对路径）")
    parser.add_argument("--single", action="store_true", help="启用单面打印模式。如果不传此参数，默认执行双面打印逻辑。")
    
    args = parser.parse_args()
    input_file = os.path.abspath(args.input_pdf)
    
    if not os.path.exists(input_file):
        print(f"错误: 找不到指定的输入文件: {input_file}")
        exit(1)
        
    process_pdf(input_file, args.single)