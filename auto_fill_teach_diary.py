import asyncio
from playwright.async_api import async_playwright
import time

ENDPOINT_URL = "http://localhost:9222"

target_url="https://i.chaoxing.com/base?t=1761626641267"


async def do_filling_job(frame): 
    while True:
        edit_buttons = await frame.query_selector_all(".toForm")
        print(f"找到 {len(edit_buttons)} 个编辑日志按钮")
        if len(edit_buttons) > 0:
            original_pages_count = len(frame.page.context.pages)
            
            for i, edit_button in enumerate(edit_buttons):
                print(f"正在处理第 {i+1} 个编辑日志按钮")
                
                # 点击编辑日志按钮
                await edit_button.click()
                await asyncio.sleep(3)  # 等待新标签页打开
                
                # 获取新打开的页面
                pages = frame.page.context.pages
                if len(pages) > original_pages_count:
                    # 新页面通常是列表中的最后一个
                    new_page = pages[-1]
                    
                    try:
                        # 等待页面加载完成
                        await new_page.wait_for_load_state("networkidle")
                        
                        # 提取并显示所需信息
                        # 教学班名称
                        class_name_element = await new_page.query_selector('li[id="12"] input')
                        class_name = ""
                        if class_name_element:
                            class_name = await class_name_element.get_attribute("title")
                        print(f"教学班名称: {class_name}")
                        # 是否已经在超星平台发布了签到：是
                        # 先确保"是"被选中
                        sign_yes_element = await new_page.query_selector('li[id="40"] span[title="是"]')
                        if sign_yes_element:
                            await sign_yes_element.click()
                            sign_status = "是"
                        else:
                            # 如果已经选中，获取当前选中的值
                            sign_status_element = await new_page.query_selector('li[id="40"] div[tabindex="0"]')
                            sign_status = ""
                            if sign_status_element:
                                sign_status = await sign_status_element.text_content()
                        print(f"是否已经在超星平台发布了签到: {sign_status}")
                        
                        
                        
                        is_virtual_project = await new_page.query_selector('li[id="17"] span[title="否"]')
                        if is_virtual_project:
                            await is_virtual_project.click()
                            sign_status = "否"
                        # else:
                        #     # 如果已经选中，获取当前选中的值
                        #     sign_status_element = await new_page.query_selector('li[id="17"] div[tabindex="0"]')
                        #     sign_status = ""
                        #     if sign_status_element:
                        #         sign_status = await sign_status_element.text_content()
                        print(f"是否已经在超星平台发布了签到: {sign_status}")
                        
                        # 理论学时
                        theory_hours_element = await new_page.query_selector('li[id="19"] input')
                        theory_hours = ""
                        if theory_hours_element:
                            # 填充理论学时为1
                            await theory_hours_element.fill("1")
                            theory_hours = "1"
                        print(f"理论学时: {theory_hours}")
                        
                        # 授课内容及课后作业：填 xxx
                        content_element = await new_page.query_selector('li[id="9"] .fsw-ul-edit')
                        if content_element:
                            await content_element.fill("xxx")
                            content = "xxx"
                        else:
                            content = ""
                        print(f"授课内容及课后作业: {content}")
                        
                        # 互动次数：填 5
                        interaction_element = await new_page.query_selector('li[id="10"] input')
                        if interaction_element:
                            await interaction_element.fill("5")
                            interaction = "5"
                        else:
                            interaction = ""
                        print(f"互动次数: {interaction}")
                        
                        # 学生参与次数：填 6
                        student_participation_element = await new_page.query_selector('li[id="11"] input')
                        if student_participation_element:
                            await student_participation_element.fill("6")
                            student_participation = "6"
                        else:
                            student_participation = ""
                        print(f"学生参与次数: {student_participation}")
                        
                        # 在指定input中填写"其他"
                        selection_box = await new_page.query_selector('li[id="8"] #selectbox-btn35')
                        if selection_box:
                            await selection_box.click()
                            await asyncio.sleep(2)
                            span_element = await  new_page.query_selector('span.g_opt_color.other_span')
                            await span_element.click()
                            await asyncio.sleep(2)
                            input_element = await new_page.query_selector('li.g_f_opt.checked.other_option input[placeholder="请输入"]')
                            
                            await input_element.fill("其他")
                        # other_input = await new_page.query_selector('input[placeholder="请输入"]')
                        # if other_input:
                        #     await other_input.fill("其他")
                            print("已填写'其他'")
                        
                        
                        # 点击提交按钮
                        submit_button = await new_page.query_selector('.apply_bottom_btns button')
                        if submit_button:
                            await submit_button.click()
                            print("已点击提交按钮")
                        else:
                            print("未找到提交按钮")
                        
                        await asyncio.sleep(2)
                        
                    except Exception as e:
                        print(f"处理第 {i+1} 个表单时出错: {e}")
                    
                    # 关闭新打开的页面
                    await new_page.close()
                    await asyncio.sleep(0.5)  # 等待页面关闭
                    
                else:
                    print(f"点击第 {i+1} 个编辑日志按钮后未打开新页面")
                
                
                # await asyncio.sleep(50000)
        next_week_button = await frame.query_selector(".nextWeek")
        if next_week_button:
            await next_week_button.click()
            await asyncio.sleep(1)  # 等待页面更新

async def fill_teach_diaries():
    # 正确的方式连接到已经启动的 Chrome 调试实例
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(ENDPOINT_URL)
        # 获取第一个上下文（通常只有一个）
        context = browser.contexts[0]
        
        # 获取第一个页面
        page = context.pages[0] if context.pages else await context.new_page()
        
        # 目标页面URL
        # 导航到目标页面
        await page.goto(target_url)
        print("已导航到目标页面")
        
        # 在所有frames中寻找并点击"教学日志"
        found_teach_log = False
        for frame in page.frames:
            teach_log_element = await frame.query_selector('h3[title="教学日志"]')
            if teach_log_element:
                print("找到教学日志标题，正在点击...")
                await teach_log_element.click()
                found_teach_log = True
                await page.wait_for_timeout(1000)  # 等待页面加载
                break
        
        if not found_teach_log:
            print("未找到教学日志元素")
            # 尝试在主页面查找
            teach_log_element = await page.query_selector('h3[title="教学日志"]')
            if teach_log_element:
                print("在主页面找到教学日志标题，正在点击...")
                await teach_log_element.click()
                await page.wait_for_timeout(1000)  # 等待页面加载
            else:
                print("在主页面也未找到教学日志元素")
        
        # 在所有frames中寻找selectWeek容器，然后不断点击prevWeek直到第一周
        select_week_found = False
        target_frame = None
        select_week_container = None
        
        # 首先在所有frames中寻找selectWeek容器
        for frame in page.frames:
            container = await frame.query_selector(".selectWeek")
            if container:
                print(f"在frame {frame.name} 中找到selectWeek容器")
                select_week_container = container
                target_frame = frame
                select_week_found = True
                break
        
        # 如果在frames中没找到，则在主页面查找
        if not select_week_found:
            container = await page.query_selector(".selectWeek")
            if container:
                print("在主页面找到selectWeek容器")
                select_week_container = container
                target_frame = page
                select_week_found = True
        
        # 如果找到了selectWeek容器，则开始点击prevWeek直到第一周
        if select_week_found and target_frame:
            while True:
                # 获取当前周数
                current_week_element = await target_frame.query_selector(".selectWeek .week")
                if current_week_element:
                    current_week_text = await current_week_element.text_content()
                    # 提取周数数字
                    current_week = int(current_week_text.replace("第", "").replace("周", ""))
                    print(f"当前是第{current_week}周")
                    
                    # 如果已经是第一周，停止点击
                    if current_week <= 6:
                    # if current_week <= 1:
                        print("已到达第一周")
                        await do_filling_job(target_frame)
                        break
                    
                    # 在相同的frame中查找并点击prevWeek按钮
                    prev_week_button = await target_frame.query_selector(".prevWeek")
                    if prev_week_button:
                        print("正在点击prevWeek按钮...")
                        await prev_week_button.click()
                        await page.wait_for_timeout(500)  # 等待页面更新
                    else:
                        print("未找到prevWeek按钮")
                        break
                else:
                    print("未找到当前周数元素")
                    break
        else:
            print("未找到selectWeek容器")
        
        await browser.close()

# 运行主函数
asyncio.run(fill_teach_diaries())