#!/usr/bin/env python3
"""
微信公众号自动发布工具
"""

import argparse
import json
import os
import sys
import requests
import markdown
from datetime import datetime

# 配置文件路径
CONFIG_FILE = os.path.expanduser("~/.openclaw/workspace/skills/wechat-publisher/config/config.json")

def load_config():
    """加载配置"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_config(config):
    """保存配置"""
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

def get_access_token(app_id, app_secret):
    """获取微信访问令牌"""
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": app_id,
        "secret": app_secret
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if "access_token" in data:
            return data["access_token"]
        else:
            print(f"❌ 获取access_token失败: {data}")
            return None
    except Exception as e:
        print(f"❌ 请求失败: {e}")
        return None

def upload_image(access_token, image_path):
    """上传图片素材"""
    url = f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={access_token}"
    
    try:
        with open(image_path, 'rb') as f:
            files = {'media': f}
            response = requests.post(url, files=files, timeout=30)
            data = response.json()
            
            if "url" in data:
                return data["url"]
            else:
                print(f"❌ 上传图片失败: {data}")
                return None
    except Exception as e:
        print(f"❌ 上传图片失败: {e}")
        return None

def markdown_to_html(md_file):
    """Markdown转HTML"""
    with open(md_file, 'r', encoding='utf-8') as f:
        md_content = f.read()
    
    # 转换Markdown为HTML
    html_content = markdown.markdown(
        md_content,
        extensions=['tables', 'fenced_code', 'toc']
    )
    
    # 添加微信样式
    styled_html = f"""
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', sans-serif; line-height: 1.8; color: #333; }}
            h1 {{ font-size: 24px; font-weight: bold; color: #000; margin: 20px 0; }}
            h2 {{ font-size: 20px; font-weight: bold; color: #333; margin: 18px 0; }}
            h3 {{ font-size: 18px; font-weight: bold; color: #444; margin: 16px 0; }}
            p {{ margin: 12px 0; }}
            table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
            th {{ background-color: #f5f5f5; font-weight: bold; }}
            code {{ background-color: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-family: monospace; }}
            blockquote {{ border-left: 4px solid #ddd; margin: 16px 0; padding-left: 16px; color: #666; }}
        </style>
    </head>
    <body>
        {html_content}
    </body>
    </html>
    """
    
    return styled_html

def publish_article(access_token, title, content, author="来福财经", digest=""):
    """发布图文消息"""
    url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}"
    
    data = {
        "articles": [{
            "title": title,
            "content": content,
            "author": author,
            "digest": digest or title,
            "show_cover_pic": 1,
            "content_source_url": "",
            "need_open_comment": 1,
            "only_fans_can_comment": 0
        }]
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        
        if "media_id" in result:
            return {
                "status": "success",
                "media_id": result["media_id"],
                "message": "文章已保存为草稿"
            }
        else:
            return {
                "status": "error",
                "message": result.get("errmsg", "未知错误")
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def submit_publish(access_token, media_id):
    """提交发布（从草稿发布）"""
    url = f"https://api.weixin.qq.com/cgi-bin/freepublish/submit?access_token={access_token}"
    
    data = {
        "media_id": media_id
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        
        if result.get("errcode") == 0:
            return {
                "status": "success",
                "publish_id": result.get("publish_id"),
                "message": "发布任务已提交"
            }
        else:
            return {
                "status": "error",
                "message": result.get("errmsg", "发布失败")
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def cmd_config(args):
    """配置命令"""
    config = {
        "app_id": args.app_id,
        "app_secret": args.app_secret,
        "updated_at": datetime.now().isoformat()
    }
    save_config(config)
    print("✅ 配置已保存")
    print(f"AppID: {args.app_id}")
    print(f"AppSecret: {'*' * len(args.app_secret)}")

def cmd_publish(args):
    """发布命令"""
    config = load_config()
    
    if not config.get("app_id") or not config.get("app_secret"):
        print("❌ 未配置AppID和AppSecret，请先运行 config 命令")
        return
    
    print("🔄 正在获取访问令牌...")
    access_token = get_access_token(config["app_id"], config["app_secret"])
    
    if not access_token:
        print("❌ 获取访问令牌失败，请检查AppID和AppSecret")
        return
    
    print("✅ 获取访问令牌成功")
    
    # 转换Markdown为HTML
    print(f"🔄 正在转换文章: {args.file}")
    html_content = markdown_to_html(args.file)
    print("✅ 文章转换完成")
    
    # 上传封面图
    cover_url = None
    if args.cover:
        print(f"🔄 正在上传封面图: {args.cover}")
        cover_url = upload_image(access_token, args.cover)
        if cover_url:
            print(f"✅ 封面图上传成功: {cover_url}")
        else:
            print("⚠️ 封面图上传失败，继续发布")
    
    # 发布文章
    print("🔄 正在发布文章...")
    result = publish_article(
        access_token,
        args.title,
        html_content,
        args.author,
        args.digest
    )
    
    if result["status"] == "success":
        print(f"✅ {result['message']}")
        print(f"Media ID: {result['media_id']}")
        
        if args.publish_now:
            print("🔄 正在提交发布...")
            pub_result = submit_publish(access_token, result["media_id"])
            if pub_result["status"] == "success":
                print(f"✅ {pub_result['message']}")
                print(f"Publish ID: {pub_result['publish_id']}")
            else:
                print(f"❌ 发布失败: {pub_result['message']}")
    else:
        print(f"❌ 发布失败: {result['message']}")

def main():
    parser = argparse.ArgumentParser(description='微信公众号自动发布工具')
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # config 命令
    config_parser = subparsers.add_parser('config', help='配置公众号信息')
    config_parser.add_argument('--app-id', required=True, help='AppID')
    config_parser.add_argument('--app-secret', required=True, help='AppSecret')
    config_parser.set_defaults(func=cmd_config)
    
    # publish 命令
    publish_parser = subparsers.add_parser('publish', help='发布文章')
    publish_parser.add_argument('--title', required=True, help='文章标题')
    publish_parser.add_argument('--file', required=True, help='Markdown文件路径')
    publish_parser.add_argument('--cover', help='封面图片路径')
    publish_parser.add_argument('--author', default='来福财经', help='作者')
    publish_parser.add_argument('--digest', help='摘要')
    publish_parser.add_argument('--publish-now', action='store_true', help='立即发布')
    publish_parser.set_defaults(func=cmd_publish)
    
    args = parser.parse_args()
    
    if args.command:
        args.func(args)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
