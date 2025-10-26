import asyncio
from playwright.async_api import async_playwright

ENDPOINT_URL = "http://localhost:9222"

async def get_video_titles_and_status(page):
    """获取所有视频标题及其完成状态"""
    videos_info = []
    
    # 在主页面中查找标题
    title_elements = await page.query_selector_all("span.posCatalog_name")
    for title_element in title_elements:
        title_text = await title_element.inner_text()
        # 检查是否存在表示已完成的图标
        completed_icon = await title_element.evaluate_handle('el => el.parentElement.querySelector(".icon_Completed.prevTips")')
        is_completed = await completed_icon.evaluate('el => el !== null') if completed_icon else False
        videos_info.append({
            'element': title_element,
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
                    'element': title_element,
                    'title': title_text.strip(),
                    'completed': is_completed
                })
        except Exception as e:
            print(f"在iframe中查找标题时出错: {e}")
    
    return videos_info

async def handle_quiz(frame):
    '''
    判断题和单选题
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

async def play_incomplete_videos():
    # 正确的方式连接到已经启动的 Chrome 调试实例
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(ENDPOINT_URL)
        # 获取第一个上下文（通常只有一个）
        context = browser.contexts[0]
        
        # 获取第一个页面
        page = context.pages[0] if context.pages else await context.new_page()
        
        # 目标页面URL
        target_url = "https://mooc1.chaoxing.com/mycourse/studentstudy?chapterId=1051677484&courseId=256085744&clazzid=129623874&cpi=16029837&enc=eb1700953488440b4c738367e366b4f4&mooc2=1&openc=f13b41786ea3b5cc5b8e95ef8d1b987d"
        # 导航到目标页面
        await page.goto(target_url)
        print("已导航到目标页面")
        
        # 获取所有视频标题及状态
        videos_info = await get_video_titles_and_status(page)
        
        # 筛选出未完成的视频
        incomplete_videos = [video for video in videos_info if not video['completed']]
        print(f"\n找到 {len(incomplete_videos)} 个未完成的视频")
        
        # 显示所有未完成的视频
        for i, video in enumerate(incomplete_videos, 1):
            print(f"未完成视频 {i}: {video['title']}")
        
        # 逐个播放未完成的视频
        for i, video_info in enumerate(incomplete_videos, 1):
            print(f"\n准备播放第 {i} 个未完成的视频: {video_info['title']}")
            
            # 点击视频标题以打开视频
            try:
                await video_info['element'].click()
                print("已点击视频标题")
            except Exception as e:
                print(f"点击视频标题时出错: {e}")
                continue
            
            # 等待页面加载和视频准备
            await asyncio.sleep(2)
            
            try:
                # 查找包含视频播放按钮的iframe
                found_play_button = False
                for attempt in range(5):  # 最多重试5次
                    # 遍历所有iframe
                    for frame in page.frames:
                        print(f"正在搜索视频播放按钮：frame url:{frame.url}")
                        try:
                            # 尝试在当前frame中找到播放按钮
                            play_button = await frame.wait_for_selector(".vjs-big-play-button", timeout=3000)
                            found_play_button = True
                            
                            # 点击播放按钮
                            await play_button.click()
                            print("已点击播放按钮")
                            
                            # 等待视频开始播放
                            await frame.wait_for_selector(".vjs-playing", timeout=15000)
                            print("视频开始播放")
                            
                            # 获取视频时长（秒）
                            try:
                                # 获取视频时长
                                duration_display = await frame.wait_for_selector(".vjs-duration-display", timeout=3000)
                                duration_text = await duration_display.inner_text()
                                print(f"视频时长显示: {duration_text}")
                                
                                # 将时长转换为秒数
                                try:
                                    minutes, seconds = map(int, duration_text.split(":"))
                                    duration_seconds = minutes * 60 + seconds
                                    print(f"视频时长: {duration_seconds} 秒")
                                except ValueError:
                                    print("无法解析视频时长，默认使用20分钟")
                                    duration_seconds = 20 * 60  # 默认20分钟
                                
                                # 计算等待时间
                                wait_time = duration_seconds + 10
                            except Exception:
                                # 如果无法获取时长，默认等待20分钟
                                wait_time = 1200
                            
                            # 开始播放并每5秒检测是否有选择题
                            elapsed_time = 0
                            while elapsed_time < wait_time:
                                # 检测是否有选择题
                                quiz_handled = await handle_quiz(frame)
                                if quiz_handled:
                                    print("选择题已处理，继续播放视频")
                                
                                # 等待5秒
                                await asyncio.sleep(5)
                                elapsed_time += 5
                            
                            print(f"第 {i} 个未完成的视频播放完成")
                            break  # 找到并处理完播放按钮后退出循环
                            
                        except Exception:
                            # 如果当前frame中没有找到播放按钮，继续检查下一个frame
                            continue
                    
                    if found_play_button:
                        break  # 如果找到了播放按钮，退出重试循环
                    else:
                        # 如果没找到，等待几秒后重试
                        print(f"未找到播放按钮，等待3秒后重试 ({attempt + 1}/5)")
                        await asyncio.sleep(1)
                
                if not found_play_button:
                    print("未能找到播放按钮，跳过该视频")
                    continue
                
                # 如果不是最后一个视频，则等待20分钟再播放下一个
                if i < len(incomplete_videos):
                    print("等待20分钟后再播放下一个视频...")
                    await asyncio.sleep(1200)
                    
            except Exception as e:
                print(f"播放视频时出错: {e}")
                continue
        
        print("\n所有未完成的视频播放完成！")
        await browser.close()

# 运行主函数
asyncio.run(play_incomplete_videos())