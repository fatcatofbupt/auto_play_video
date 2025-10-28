import asyncio
from playwright.async_api import async_playwright
import time

ENDPOINT_URL = "http://localhost:9222"

target_url="https://mooc1.chaoxing.com/mycourse/studentstudy?chapterId=1051677797&courseId=256085748&clazzid=129623881&cpi=16029837&enc=4b5f471bcec96d3cc0b3ec31a43b0fe7&mooc2=1&openc=aab1e6c3661930392212f8170a4fbacd"
target_url="https://mooc1.chaoxing.com/mycourse/studentstudy?chapterId=1051678022&courseId=256085746&clazzid=129623877&cpi=16029837&enc=a813d20419b5f83e20575a97bcf6aed9&mooc2=1&openc=38d38b2e5cdc861f7e5dc8751947d29a"

async def get_video_titles_and_status(page):
    """获取所有视频标题及其完成状态 (改进版)"""
    videos_info = []
    
    # 在主页面中查找标题
    title_elements = await page.query_selector_all("span.posCatalog_name")
    for title_element in title_elements:
        title_text = await title_element.inner_text()
        # 检查是否存在表示已完成的图标
        completed_icon = await title_element.evaluate_handle('el => el.parentElement.querySelector(".icon_Completed.prevTips")')
        is_completed = await completed_icon.evaluate('el => el !== null') if completed_icon else False
        videos_info.append({
            'title': title_text.strip(),
            'completed': is_completed
        })
    
    # 在所有iframe中查找标题
    frames = page.frames
    for frame in frames:
        try:
            iframe_title_elements = await frame.query_selector_all("span.posCatalog_name")
            for title_element in iframe_title_elements:
                title_text = await title_element.inner_text()
                # 检查是否存在表示已完成的图标
                completed_icon = await title_element.evaluate_handle('el => el.parentElement.querySelector(".icon_Completed.prevTips")')
                is_completed = await completed_icon.evaluate('el => el !== null') if completed_icon else False
                videos_info.append({
                    'title': title_text.strip(),
                    'completed': is_completed
                })
        except Exception as e:
            print(f"在iframe中查找标题时出错: {e}")
    
    # 去重处理，避免重复添加相同标题的视频
    unique_videos = []
    seen_titles = set()
    for video in videos_info:
        if video['title'] not in seen_titles:
            seen_titles.add(video['title'])
            unique_videos.append(video)
    
    return unique_videos

async def find_video_element_by_title(page, title_text):
    """Find video element by title text (handles DOM changes)"""
    # 检查主页面
    elements = await page.query_selector_all("span.posCatalog_name")
    for element in elements:
        text = await element.inner_text()
        if text.strip() == title_text:
            return element
    
    # 检查所有iframe
    for frame in page.frames:
        try:
            elements = await frame.query_selector_all("span.posCatalog_name")
            for element in elements:
                text = await element.inner_text()
                if text.strip() == title_text:
                    return element
        except:
            continue
    
    return None

async def check_if_video_completed(page):
    print(f"check if video completed")
    """Check if the video has been completed by detecting the task point status icon"""
    try:
        # Check all frames in the page (including nested frames)
        for current_frame in page.frames:
            # Look for the task point icon element
            completion_element = await current_frame.query_selector("div.ans-job-icon.ans-job-icon-clear")
            if completion_element:
                aria_label = await completion_element.get_attribute("aria-label")
                # Check if the status has changed to "已完成"
                print(f"当前视频状态：{aria_label}")
                if aria_label == "任务点已完成":
                    print(f"Video completion detected (in frame: {current_frame.url})")
                    return True
        
        return False
    except Exception as e:
        print(f"Error checking video completion status: {e}")
        return False

async def handle_single_choice(frame):
    '''
    处理判断题和单选题
    '''
    """处理视频中的选择题"""
    try:
        # 查找题目容器
        quiz_container = await frame.query_selector("div.tkTopic")
        if not quiz_container:
            return False  # 没有找到题目
        
        print("检测到选择题，尝试完成...")
        
        # 获取所有选项
        options = await quiz_container.query_selector_all("input[type='radio'], input[type='checkbox']")
        if not options:
            print("未找到可选答案")
            return False
        
        # 尝试所有可能的选项组合
        for option in options:
            await option.click()
            print("选择了选项")
            
            # 点击提交按钮
            submit_button = await frame.query_selector("#videoquiz-submit")
            if submit_button:
                await submit_button.click()
                print("已点击提交按钮")
                
                # 等待提交结果
                await asyncio.sleep(2)
                
                # 检查是否答对
                success_message = await frame.query_selector("#InteractiveQuizTip")
                if success_message:
                    success_text = await success_message.inner_text()
                    if "恭喜你，答对了！" in success_text:
                        print("题目答对，继续学习...")
                        
                        # 点击继续学习按钮
                        continue_button = await frame.query_selector("#videoquiz-continue")
                        if continue_button:
                            await continue_button.click()
                            print("已点击继续学习按钮")
                            return True
                
                print("答案错误，尝试下一个选项")
        
        print("未能正确完成题目")
        return False
    
    except Exception as e:
        print(f"处理选择题时出错: {e}")
        return False
async def handle_multi_choice(frame):
    '''
    处理多选题，尝试所有选项组合
    '''
    try:
        print("检测到多选题，尝试完成...")
        
        # 获取所有选项
        options = await frame.query_selector_all("div.tkItem input[type='checkbox']")
        if not options or len(options) == 0:
            print("未找到可选答案")
            return False
            
        n = len(options)
        # 尝试所有非空的选项组合 (1 to 2^n - 1)
        for mask in range(1, 1 << n):
            # 清除所有已选择的选项
            for option in options:
                is_checked = await option.is_checked()
                if is_checked:
                    await option.click()
            
            # 根据当前组合选择选项
            for i in range(n):
                if mask & (1 << i):
                    await options[i].click()
            
            print(f"选择了选项组合: {[i for i in range(n) if mask & (1 << i)]}")
            
            # 点击提交按钮
            submit_button = await frame.query_selector("#videoquiz-submit")
            if submit_button:
                await submit_button.click()
                print("已点击提交按钮")
                
                # 等待提交结果
                await asyncio.sleep(2)
                
                # 检查是否答对
                span_not = await frame.query_selector("#spanNot")
                span_not_back = await frame.query_selector("#spanNotBack")
                span_not_back_point = await frame.query_selector("#spanNotBackPoint")
                
                # 检查是否显示错误提示
                is_wrong = False
                if span_not:
                    is_wrong = await span_not.is_visible()
                if not is_wrong and span_not_back:
                    is_wrong = await span_not_back.is_visible()
                if not is_wrong and span_not_back_point:
                    is_wrong = await span_not_back_point.is_visible()
                
                # 如果没有显示错误提示，则认为答对了
                if not is_wrong:
                    success_message = await frame.query_selector("#InteractiveQuizTip")
                    if success_message:
                        success_text = await success_message.inner_text()
                        if "恭喜你，答对了！" in success_text:
                            print("多选题答对，继续学习...")
                            
                            # 点击继续学习按钮
                            continue_button = await frame.query_selector("#videoquiz-continue")
                            if continue_button:
                                await continue_button.click()
                                print("已点击继续学习按钮")
                                return True
                    else:
                        # 如果没有错误提示也没有success message，可能也答对了
                        continue_button = await frame.query_selector("#videoquiz-continue")
                        if continue_button and await continue_button.is_visible():
                            await continue_button.click()
                            print("已点击继续学习按钮")
                            return True
                
                print("答案错误，尝试下一个选项组合")
        
        print("未能正确完成多选题")
        return False
        
    except Exception as e:
        print(f"处理多选题时出错: {e}")
        return False
async def find_and_handle_quiz(page):
    print(f"正在处理选择题...")
    for frame in page.frames:
        quiz_container = await frame.query_selector("div.tkTopic")
        if not quiz_container:
            continue
        # 检查题目类型
        title_element = await quiz_container.query_selector("div.tkTopic_title")
        if not title_element:
            continue
            
        title_text = await title_element.inner_text()
        print(f"题目类型：{title_text}")
        if "多选题" in title_text:
            result =  await handle_multi_choice(frame)
            if result:
                return True
        else:
            result = await handle_single_choice(frame)
            if result:
                return True
    return False
async def find_and_click_play_button(page):
    found_play_button=False
    for frame in page.frames:
        print(f"正在搜索视频播放按钮：frame url:{frame.url}")
        try:
            # 尝试在当前frame中找到播放按钮
            play_button = await frame.wait_for_selector(".vjs-big-play-button", timeout=3000)
            found_play_button=True
            # 点击播放按钮
            await play_button.click()
            print("已点击播放按钮")
        except Exception as e:
            pass
    if found_play_button== False:
        print(f"未找到播放按钮!!!!!")
    return found_play_button
async def play_incomplete_videos():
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
        
        # 获取所有视频标题及状态
        videos_info = await get_video_titles_and_status(page)
        
        # 筛选出未完成的视频
        incomplete_videos = [video for video in videos_info if not video['completed']]
        print(f"\n找到 {len(incomplete_videos)} 个未完成的视频")
        
        # # 显示所有未完成的视频
        # for i, video in enumerate(incomplete_videos, 1):
        #     print(f"未完成视频 {i}: {video['title']}")
        
        # 逐个播放未完成的视频
        for i, video_info in enumerate(incomplete_videos, 1):
            print(f"\n准备播放第 {i} 个未完成的视频: {video_info['title']}")
            
            # RE-FIND the element each time (critical fix for stale references)
            await page.reload()  # 确保页面状态最新
            await asyncio.sleep(2)
            
            # 再次获取视频状态，确保准确性
            videos_info = await get_video_titles_and_status(page)
            incomplete_videos = [video for video in videos_info if not video['completed']]
            
            # 重新查找当前视频元素
            video_element = await find_video_element_by_title(page, video_info['title'])
            if not video_element:
                print(f"无法找到视频元素: {video_info['title']}")
                continue
            
            # 点击视频标题以打开视频
            try:
                await video_element.click()
                print("已点击视频标题")
                await page.wait_for_load_state("networkidle", timeout=10000)  # Wait for page to stabilize
            except Exception as e:
                print(f"点击视频标题时出错: {e}")
                continue
            
            # 等待页面加载和视频准备
            await asyncio.sleep(3)
            
            result = await find_and_click_play_button(page)
            if not result:
                print("未找到播放按钮")
                continue
            while True:
                print(f"看看是不是有选择题！！")
                result = await find_and_handle_quiz(page)
                print("选择题已处理，继续播放视频")
                result =  await check_if_video_completed(page)
                if result:
                    print("Video playback completed successfully")
                    break
                await asyncio.sleep(5)
            
        
        print("\n所有未完成的视频播放完成！")
        await browser.close()

# 运行主函数
asyncio.run(play_incomplete_videos())
