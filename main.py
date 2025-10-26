from playwright.sync_api import sync_playwright, Page
import time
from urllib.parse import urljoin

ENDPOINT_URL = "http://localhost:9222"


def click_play_button(page):
    """在视频播放页面点击播放按钮"""
    play_button_selector = "button.vjs-big-play-button[type=button][title='播放视频'][aria-disabled=false]"
    page.wait_for_selector(play_button_selector, timeout=10000)
    play_button = page.query_selector(play_button_selector)
    if play_button:
        play_button.click()
        print("✅ 播放按钮已点击")
    else:
        print("❌ 未找到播放按钮")
   
    time.sleep(50)

def process_task_title_links(page):
    """查找 h2.task-title 并逐个点击"""
    task_titles = page.query_selector_all("h2.task-title")
    print(f"🔍 共找到 {len(task_titles)} 个 h2.task-title")

    for index, title in enumerate(task_titles):
        print(f"👉 正在点击第 {index + 1} 个 h2.task-title...")
        title.click()
        iframe = page.frame_locator("#frame_content-zj")
        span_texts = iframe.locator("span").all_text_contents()
        if span_texts:
            print("📄 iframe 中所有 span 的文本内容：")
            for i, text in enumerate(span_texts):
                if text.strip():  # 过滤空文本
                    print(f"{i+1}. {text.strip()}")
        else:
            print("❌ iframe 中未找到任何 span 元素或文本为空")

        # 返回上一页继续下一个 task-title
        page.go_back()
        page.wait_for_load_state("domcontentloaded")
def main():
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(ENDPOINT_URL)
        contexts = browser.contexts
        context = contexts[0] if contexts else browser.new_context()

      # 获取当前上下文中所有已打开的页面
        pages = context.pages


        # 在每个现有页面中查找 h2.task-title
        for idx, page in enumerate(pages):
            print(f"\n🔍 正在检查第 {idx + 1} 个页面: {page.url}")
            task_titles = page.query_selector_all("h2.task-title")

            if task_titles:
                print(f"✅ 在页面 {page.url} 中找到 {len(task_titles)} 个 h2.task-title")
                # 调用处理函数逐个点击
                process_task_title_links(page)
            else:
                print(f"❌ 在页面 {page.url} 中未找到 h2.task-title")
                print("🏁 所有任务已完成，正在退出...")
                page.close()
                browser.close()


if __name__ == "__main__":
    main()