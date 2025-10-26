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
        
        # 获取所有视频元素
        video_elements = await page.query_selector_all("iframe[objectid]")
        print(f"\n找到 {len(video_elements)} 个视频元素")
        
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
            await asyncio.sleep(10)
            
            # 查找当前页面中的视频元素（可能需要重新获取）
            current_video_elements = await page.query_selector_all("iframe[objectid]")
            if not current_video_elements:
                print("未找到视频元素")
                continue
                
            # 通常最新打开的视频是最后一个iframe中的视频
            video_element = current_video_elements[-1]
            
            try:
                # 切换到视频iframe内部
                frame = await video_element.content_frame()
                
                # 等待播放按钮出现
                play_button = await frame.wait_for_selector(".vjs-big-play-button", timeout=10000)
                
                # 点击播放按钮
                await play_button.click()
                print("已点击播放按钮")
                
                # 等待视频开始播放
                await frame.wait_for_selector(".vjs-playing", timeout=15000)
                print("视频开始播放")
                
                # 等待20分钟（1200秒）
                print("等待20分钟...")
                await asyncio.sleep(1200)
                print(f"第 {i} 个未完成的视频播放完成")
                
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