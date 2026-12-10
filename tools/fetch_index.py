# -*- coding: utf-8 -*-
"""
第一步：抓取 howtocook.aiursoft.com 的菜谱索引（中文菜名 → 图片地址）

策略：
  站点是 ASP.NET 服务端渲染，列表页每次 24 条，靠 /Recipes/LoadMore?page=N 翻页。
  每张卡片结构固定：<a href="/Recipes/Detail/{id}"> ... <img src="/download/recipe-images/{hash}.jpg" alt="{菜名}">
  中文站需要先带 Cookie 切 culture=zh-CN，否则 alt 是英文。

产物：tools/remote-index.json  [{ id, name, img, detailId }]
只用标准库，不需要装包。
"""
import io
import json
import os
import re
import sys
import html
import time
import urllib.request

BASE = 'https://howtocook.aiursoft.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'remote-index.json')

_cookie = ''


def get(url, retry=2):
    global _cookie
    for i in range(retry + 1):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA,
                'Accept-Language': 'zh-CN,zh;q=0.9',
                'Cookie': _cookie,
            })
            with urllib.request.urlopen(req, timeout=25) as r:
                # 记下 Set-Cookie，后续请求复用（保持中文语种）
                sc = r.headers.get('Set-Cookie')
                if sc and 'culture' in sc.lower():
                    _cookie = sc.split(';')[0]
                return r.read().decode('utf-8', 'ignore')
        except Exception as e:
            if i == retry:
                raise e
            time.sleep(1.2)


# 卡片解析：先切出每张 <a href="/Recipes/Detail/xxx"> ... </a>，再从里面取 img
CARD_RE = re.compile(
    r'<a\s+href="/Recipes/Detail/(\d+)"[^>]*>(.*?)</a>', re.S)
IMG_RE = re.compile(r'<img\s+src="(/download/recipe-images/[^"]+)"[^>]*alt="([^"]*)"', re.S)
IMG_RE_ALT_FIRST = re.compile(r'<img[^>]*alt="([^"]*)"[^>]*src="(/download/recipe-images/[^"]+)"', re.S)


def parse_cards(htmltext):
    out = []
    for m in CARD_RE.finditer(htmltext):
        detail_id, inner = m.group(1), m.group(2)
        img, name = None, None
        hit = IMG_RE.search(inner)
        if hit:
            img, name = hit.group(1), hit.group(2)
        else:
            hit2 = IMG_RE_ALT_FIRST.search(inner)
            if hit2:
                name, img = hit2.group(1), hit2.group(2)
        if not img:
            continue
        name = html.unescape(name or '').strip()
        if not name or name.lower() == 'logo':
            continue
        out.append({
            'detailId': int(detail_id),
            'name': name,
            'img': BASE + img.split('?')[0],
        })
    return out


def main():
    # 1) 切中文
    get(BASE + '/Culture/Set?culture=zh-CN&returnUrl=/Recipes')

    seen = {}
    page = 1
    empty_streak = 0
    while page <= 40:
        url = BASE + '/Recipes/LoadMore?page=%d' % page if page > 1 else BASE + '/Recipes'
        try:
            txt = get(url)
        except Exception as e:
            print('  翻页失败 page=%d: %s' % (page, e))
            break
        cards = parse_cards(txt)
        new = 0
        for c in cards:
            key = c['detailId']
            if key not in seen:
                seen[key] = c
                new += 1
        print('  page %-2d → %2d 条（新增 %2d，累计 %3d）' % (page, len(cards), new, len(seen)))
        if not cards:
            empty_streak += 1
            if empty_streak >= 2:
                break
        else:
            empty_streak = 0
        if new == 0 and page > 3:
            break
        page += 1
        time.sleep(0.35)

    data = sorted(seen.values(), key=lambda x: x['detailId'])
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    print()
    print('索引完成：%d 道菜 → %s' % (len(data), OUT))
    for c in data[:8]:
        print('  %-3s %s  %s' % (c['detailId'], c['name'], c['img'].rsplit('/', 1)[-1]))


if __name__ == '__main__':
    main()
