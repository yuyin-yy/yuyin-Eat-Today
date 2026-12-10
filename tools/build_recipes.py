# -*- coding: utf-8 -*-
"""
从 HowToCook 源站抓取 60 道「有配图」的菜谱，解析并生成项目数据文件。

为什么走这条路（方案 A）：
  源站 176 道菜带真实照片，但菜名与原手写的 60 道重叠很少。
  与其保留「一半照片一半插画」的混排，不如直接换成源站有图的菜，
  图文一一对应，内容仍是真实开源菜谱（Unlicense 公共领域）。

用法：
  python tools/build_recipes.py --fetch-only   # 只抓取，输出 tools/recipes-raw.json
  python tools/build_recipes.py                # 抓取 + 压缩图片 + 生成 7 个数据文件 + image-map.js
"""
import html as html_lib
import io
import json
import os
import re
import sys
import time
import urllib.request

BASE = 'https://howtocook.aiursoft.com'
COOKIE = '.AspNetCore.Culture=c%3Dzh-CN%7Cuic%3Dzh-CN'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0 Safari/537.36',
    'Cookie': COOKIE,
    'Accept-Language': 'zh-CN,zh;q=0.9',
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'static', 'img', 'recipes')
RAW_PATH = os.path.join(ROOT, 'tools', 'recipes-raw.json')
INDEX_PATH = os.path.join(ROOT, 'tools', 'remote-index.json')
META_PATH = os.path.join(ROOT, 'tools', 'recipes-meta.json')

# 图片规格：宽 420px、质量 72 的渐进式 JPG，实测 12~24KB/张
IMG_W = 340
IMG_Q = 62

# 分类计划：(cid, 文件名, id 前缀, 分类名, 菜名列表)
PLAN = [
    ('c1', 'meat', 'm', '荤菜',
     ['湖南家常红烧肉', '宫保鸡丁', '小炒黄牛肉', '糖醋排骨', '回锅肉', '新疆大盘鸡',
      '梅菜扣肉', '口水鸡', '水煮牛肉', '黑椒牛柳', '啤酒鸭', '香菇滑鸡']),
    ('c2', 'veg', 'v', '素菜',
     ['虎皮青椒', '手撕包菜', '上汤娃娃菜', '鱼香茄子', '地三鲜', '干锅花菜',
      '麻婆豆腐', '蒜蓉空心菜', '白灼菜心', '凉拌木耳', '鸡蛋羹']),
    ('c3', 'fish', 'f', '水产',
     ['清蒸鲈鱼', '油焖大虾', '蒜蓉虾', '烤鱼', '白灼虾', '鳊鱼炖豆腐', '糖醋鲤鱼',
      '小龙虾', '蒜香黄油虾']),
    ('c4', 'soup', 's', '汤粥',
     ['羊肉汤', '玉米排骨汤', '银耳莲子粥', '昂刺鱼豆腐汤', '陈皮排骨汤',
      '菌菇炖乳鸽', '勾芡香菇汤', '西红柿豆腐汤羹', '朱雀汤']),
    ('c5', 'staple', 't', '主食',
     ['扬州炒饭', '日式咖喱饭', '意式肉酱面', '陕西油泼面', '韩式拌饭',
      '西红柿鸡蛋挂面', '炒方便面', '河南蒸面条']),
    ('c6', 'breakfast', 'b', '早餐',
     ['烙饼', '烤蛋挞', '英式司康', '空气炸锅羊排', '速冻汤圆']),
    ('c7', 'dessert', 'd', '甜品饮品',
     ['戚风蛋糕', '提拉米苏', '酸奶意式奶冻', '雪花酥', '玛格丽特饼干', '柠檬水']),
]

# 含这些词的分句删掉：菜谱小程序出现疗效表述容易被判成医疗内容
BAN_WORDS = ['功效', '养生', '滋补', '食疗', '治疗', '预防', '免疫', '补血', '补气',
             '健脾', '养胃', '壮阳', '抗癌', '排毒', '美容', '延缓衰老', '温补',
             '调理', '保健', '营养价值', '营养成分', '驱寒', '祛湿', '润肺', '安神',
             '暖身', '增强体质']

UNITS = ['g', 'kg', 'ml', 'l', 'cup', '个', '只', '根', '瓣', '片', '勺', '碗', '杯', '张',
         '块', '颗', '粒', '包', '袋', '把', '撮', '滴', '斤', '两', '头', '条', '枚', '盒',
         '汤匙', '茶匙', '小勺', '大匙', '克', '毫升', '千克', '公斤', '份']
UALT = '|'.join(sorted(UNITS, key=len, reverse=True))
UNIT_ALIAS = {'克': 'g', '毫升': 'ml', '千克': 'kg', '公斤': 'kg', '汤匙': '勺',
              '茶匙': '勺', '小勺': '勺', '大匙': '勺', 'l': 'ml', 'L': 'ml',
              '小块': '块', '大块': '块', '小把': '把', '小碗': '碗', '大碗': '碗'}
CN_NUM = {'半': 0.5, '一': 1, '两': 2, '二': 2, '三': 3, '四': 4, '五': 5,
          '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}

WATER = ('水', '清水', '开水', '热水', '冰水', '温水', '纯净水')

# 这些是列表小标题，不是食材
FAKE_NAMES = {'必须配料', '必备配料', '配料', '辅料', '调料', '食材', '原料', '工具',
              '必备', '可选', '其他', '说明', '主料'}

# 调料不该被标成「主料」（页面上主料有实心圆点）
CONDIMENT = ('油', '盐', '糖', '生抽', '老抽', '酱油', '料酒', '醋', '淀粉', '鸡精',
             '味精', '蚝油', '豆瓣酱', '胡椒', '花椒', '冰糖')


def mark_main(ings):
    """只把第一种食材标为主料：源站的计算列表通常就是主料在前，
    再往后多是葱姜蒜和调料，标成主料反而误导"""
    for i, it in enumerate(ings):
        it['main'] = 1 if i == 0 else 0


# ----------------------------------------------------------------- 抓取
def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


# ----------------------------------------------------------------- 文本工具
def text_of(fragment):
    t = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', fragment)
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = html_lib.unescape(t).replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', t).strip()


def section(body, title):
    m = re.search(r'<h2[^>]*>\s*' + re.escape(title) + r'\s*</h2>', body)
    if not m:
        return ''
    start = m.end()
    chunk = body[start:start + 12000]
    nxt = re.search(r'<h2[^>]*>', chunk)
    if nxt:
        chunk = chunk[:nxt.start()]
    # 页脚导航会混进来（「主页」「Aiursoft」这类），在社区内容/页脚处截断
    for stop in ('社区内容', '<h4', '<footer', '贡献者'):
        i = chunk.find(stop)
        if i > -1:
            chunk = chunk[:i]
    return chunk


def lis(chunk):
    out = []
    for m in re.finditer(r'(?is)<li[^>]*>(.*?)</li>', chunk):
        t = text_of(m.group(1))
        t = re.sub(r'^[-*·]\s*', '', t)
        if t:
            out.append(t)
    return out


# ----------------------------------------------------------------- 用量解析
def norm_unit(u):
    u = (u or '').strip()
    return UNIT_ALIAS.get(u, u or '份')


def _num(tok):
    if tok in CN_NUM:
        return CN_NUM[tok]
    try:
        return float(tok)
    except ValueError:
        return None


def qty_at_start(s):
    """'1 盒内脂豆腐' / '两瓣大蒜' / '20-30g 五花肉' → (数量, 单位, 名称)"""
    m = re.match(r'^([\d.]+|半|[一二两三四五六七八九十])\s*'
                 r'(?:[-~—至]\s*[\d.]+\s*)?(' + UALT + r')\s*(.*)$', s)
    if not m:
        return None
    a = _num(m.group(1))
    if a is None:
        return None
    return a, norm_unit(m.group(2)), m.group(3)


def qty_at_end(s):
    """'羊肉 300g' / '鸡蛋 1.5 个' → (名称, 数量, 单位)"""
    m = re.search(r'^(.*?)\s*([\d.]+|半|[一二两三四五六七八九十])\s*(' + UALT + r')$', s)
    if not m:
        return None
    a = _num(m.group(2))
    if a is None:
        return None
    return m.group(1), a, norm_unit(m.group(3))


def clean_name(n):
    n = re.sub(r'[（(][^）)]*[）)]', '', n)
    n = n.replace('=', ' ').replace('＝', ' ')
    n = re.split(r'[，,；;]', n)[0]
    n = re.split(r'[，,；;]', n)[0]
    n = re.sub(r'\s+', ' ', n).strip(' 　:：,，.。*-')
    n = re.sub(r'^(约|大约|需|需要|必备|可选)[:：]?', '', n)
    # 「蛋挞皮 品牌不限 整包蛋挞皮」这类混进了描述 → 取第一段
    if ' ' in n:
        first = n.split(' ')[0]
        if len(first) >= 2:
            n = first
    return n[:14]


def qty_anywhere(s):
    """'牛奶 200 毫升 普通袋装' / '盐 3-5g' → (名称, 数量, 单位)"""
    m = re.search(r'([\d.]+)\s*[-~—至]\s*[\d.]+\s*(' + UALT + r')', s)
    if m:
        return s[:m.start()], float(m.group(1)), norm_unit(m.group(2))
    m = re.search(r'([\d.]+|半|[一二两三四五六七八九十])\s*(' + UALT + r')', s)
    if not m:
        return None
    a = _num(m.group(1))
    if a is None:
        return None
    nm = s[:m.start()]
    return nm, a, norm_unit(m.group(2))


def split_item(line):
    """返回 (名称, 数量, 单位)；识别不出数量时按「适量」处理"""
    s = line.strip().rstrip('。').strip()
    # 括号里的补充说明先摘掉，避免「鸡蛋 8 个（普通鸡蛋即可）」把名称污染
    s = re.sub(r'[（(][^）)]*[）)]', '', s)
    s = re.sub(r'\*?注[:：][^，,。;；]*', '', s)
    s = s.replace('½', '0.5').replace('¼', '0.25').replace('＝', '=').replace('=', ' ')
    for a_, b_ in (('小块', '块'), ('大块', '块'), ('小把', '把'),
                   ('小碗', '碗'), ('大碗', '碗'), ('小包', '包')):
        s = s.replace(a_, b_)
    s = re.sub(r'\s+', ' ', s).strip(' 　,，;；')
    s = s.replace('约', '').replace('大约', '')

    hit = qty_at_start(s)
    if hit:
        a, u, nm = hit
        return clean_name(nm), a, u
    hit = qty_anywhere(s)
    if hit:
        nm, a, u = hit
        return clean_name(nm), a, u
    if re.search(r'(适量|少许|若干|按需)$', s):
        nm = re.sub(r'(适量|少许|若干|按需)$', '', s)
        return clean_name(nm), 1, '适量'
    return clean_name(s), 1, '份'


def parse_ingredients(chunk):
    out = []
    if '<table' in chunk:
        for row in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', chunk):
            cells = re.findall(r'(?is)<t[dh][^>]*>(.*?)</t[dh]>', row)
            if len(cells) < 2:
                continue
            nm = text_of(cells[0])
            qty = text_of(cells[1])
            if nm in ('原料', '食材', '材料') or not re.search(r'\d|半', qty):
                continue
            hit = qty_at_start(qty) or qty_anywhere(qty)
            if not hit:
                continue
            a, u = hit[0], hit[1]
            out.append({'n': clean_name(nm), 'a': round(a, 1), 'u': u})
    else:
        for line in lis(chunk):
            if re.match(r'^(每份|每次|按照|原料|食材|工具)', line):
                continue
            n, a, u = split_item(line)
            if not n:
                continue
            parts = [x for x in re.split(r'、', n) if len(x.strip()) >= 1]
            if len(parts) > 1:
                for x in parts:
                    out.append({'n': clean_name(x), 'a': round(a, 1), 'u': u})
            else:
                out.append({'n': n, 'a': round(a, 1), 'u': u})

    # 同名同单位合并
    merged, idx = [], {}
    for it in out:
        key = it['n'] + '|' + it['u']
        if key in idx:
            merged[idx[key]]['a'] = round(merged[idx[key]]['a'] + it['a'], 1)
        else:
            idx[key] = len(merged)
            merged.append(it)
    return merged[:18]


# ----------------------------------------------------------------- 步骤解析
def pick_timer(text):
    total = 0
    for m in re.finditer(r'(\d+(?:\.\d+)?|半)\s*(小时|个小时|分钟|秒钟|秒)', text):
        v = 0.5 if m.group(1) == '半' else float(m.group(1))
        u = m.group(2)
        sec = int(v * 3600 if '小时' in u else (v * 60 if '分钟' in u else v))
        if 5 <= sec <= 4 * 3600:
            total = max(total, sec)
    return total


def parse_steps(chunk):
    """只取 <ol> 里的 li（<ul> 是作者补充说明，不是步骤）"""
    steps, notes, cur = [], [], ''
    for m in re.finditer(r'(?is)<h3[^>]*>(.*?)</h3>|<ol[^>]*>(.*?)</ol>|<ul[^>]*>(.*?)</ul>', chunk):
        if m.group(1) is not None:
            cur = text_of(m.group(1))
        elif m.group(2) is not None:
            for t in lis(m.group(2)):
                steps.append({'t': t, 'sec': cur})
        else:
            notes.extend(lis(m.group(3)))

    # 同一道菜若给了「简易版 / 复杂版」两套，只保留第一套（否则步骤会重复且互相矛盾）
    secs = []
    for s in steps:
        if s['sec'] and s['sec'] not in secs:
            secs.append(s['sec'])
    if len(secs) >= 2:
        alt = [k for k in secs if re.search(r'(简易|简单|懒人|复杂|进阶|另一种|备选|替换)', k)]
        if alt and len(alt) < len(secs):
            keep = [k for k in secs if k not in alt]
            steps = [s for s in steps if s['sec'] in keep]

    # 仍然过多时，反复合并「最短的相邻两步」，尽量保留细节
    while len(steps) > 18:
        best_i, best_len = 0, 10 ** 9
        for i in range(len(steps) - 1):
            L = len(steps[i]['t']) + len(steps[i + 1]['t'])
            if L < best_len:
                best_len, best_i = L, i
        a, b = steps[best_i], steps[best_i + 1]
        steps[best_i] = {'t': a['t'] + '；' + b['t'], 'sec': a['sec']}
        del steps[best_i + 1]

    out, last_sec = [], None
    for s in steps:
        t = s['t'].strip().rstrip('；;')
        if not t:
            continue
        if len(t) > 190:
            t = t[:188] + '…'
        if s['sec'] and s['sec'] != last_sec:
            t = '【' + s['sec'] + '】' + t
        last_sec = s['sec']
        item = {'t': t}
        sec = pick_timer(t)
        if sec:
            item['timer'] = sec
        out.append(item)
        if len(out) >= 18:
            break
    return out, notes


# ----------------------------------------------------------------- 其它字段
def clean_desc(raw, name=''):
    if not raw:
        return ''
    raw = re.sub(r'(制作|烹饪|整个烹饪)?过程(大约)?需要[^，。]*[。，]?', '', raw)
    parts = re.split(r'[，。；！]', raw)
    keep = []
    for p in parts:
        p = p.strip()
        if not p or len(p) < 2:
            continue
        if any(w in p for w in BAN_WORDS):
            continue
        if p.startswith(('富含', '含有', '本品')):
            continue
        keep.append(p)
    # 开头那句通常是「XX是一道…」，名字在卡片上已经显示了，去掉
    if keep and name and name in keep[0]:
        keep = keep[1:]

    out = ''
    for p in keep:
        cand = (out + '，' + p) if out else p
        if len(cand) > 46:
            break
        out = cand
    if not out and keep:
        out = keep[0][:44] + '…'
    return out


def _durations(text):
    """把一段话里出现的时长全部抽成分钟（支持「一小时」「一个半小时」「半小时」）"""
    out = []
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*小时', text):
        out.append(int(float(m.group(1)) * 60))
    for m in re.finditer(r'(\d+)\s*分钟', text):
        out.append(int(m.group(1)))
    for m in re.finditer(r'([一二两三四五六七八九十])\s*个?\s*半\s*小时', text):
        out.append(int(CN_NUM[m.group(1)] * 60 + 30))
    for m in re.finditer(r'半\s*个?\s*小时', text):
        out.append(30)
    for m in re.finditer(r'([一二两三四五六七八九十])\s*个?\s*小时', text):
        out.append(int(CN_NUM[m.group(1)] * 60))
    for m in re.finditer(r'([一二两三四五六七八九十])\s*分钟', text):
        out.append(int(CN_NUM[m.group(1)]))
    return [x for x in out if 3 <= x <= 600]


def calc_time(desc_raw, steps):
    """取描述里「最后一个不超过 3 小时」的时长：太长的通常是冷藏/腌制这类等待时间"""
    ds = _durations(desc_raw or '')
    short = [d for d in ds if d <= 180]
    if short:
        return max(5, short[-1])
    if ds:
        return max(5, min(ds))
    total = sum(s.get('timer', 0) for s in steps) / 60.0
    return max(10, int(round((total * 1.6 + 8) / 5) * 5))


def calc_kcal(kcal, ings):
    """源站给的是整道菜的估算值，折算成每人份"""
    if not kcal:
        return 0
    grams = sum(i['a'] for i in ings
                if i['u'] in ('g', 'ml') and not any(w in i['n'] for w in WATER))
    servings = max(1, min(8, int(round(grams / 350.0)) or 1))
    v = kcal / servings
    while v > 900 and servings < 8:
        servings += 1
        v = kcal / servings
    v = max(120, min(900, v))   # 源站个别菜卡路里明显失真，钳到合理区间
    return int(round(v / 10.0) * 10)


CUISINE = {
    '川味': ['宫保鸡丁', '水煮牛肉', '回锅肉', '麻婆豆腐', '鱼香茄子', '口水鸡'],
    '湘味': ['湖南家常红烧肉', '小炒黄牛肉'],
    '粤式': ['白灼虾', '白灼菜心', '清蒸鲈鱼', '香菇滑鸡'],
    '西北': ['陕西油泼面', '新疆大盘鸡', '羊肉汤'],
    '烘焙': ['戚风蛋糕', '提拉米苏', '烤蛋挞', '英式司康'],
    '饮品': ['柠檬水'],
    '空气炸锅': ['空气炸锅鸡翅中', '空气炸锅羊排'],
}


def calc_tags(name, cid, time, diff):
    tags = []
    for k, names in CUISINE.items():
        if name in names:
            tags.append(k)
    if cid == 'c4':
        tags.append('汤品')
    if time <= 20:
        tags.append('快手')
    if time >= 50 and cid in ('c1', 'c3'):
        tags.append('硬菜')
    if diff <= 2:
        tags.append('新手友好')
    if cid == 'c1':
        tags.append('下饭')
    out = []
    for t in tags:
        if t not in out:
            out.append(t)
    if not out:
        out = ['家常']          # 列表里标签位不留空
    return out[:3]


# ----------------------------------------------------------------- 详情解析
def parse_detail(html):
    body = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', '', html)

    m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    name = text_of(m.group(1)) if m else ''

    diff = 3
    md = re.search(r'难度</div>.*?<h3[^>]*>\s*(\d)\s*</h3>', body, re.S)
    if md:
        diff = max(1, min(5, int(md.group(1))))

    kcal = 0
    mk = re.search(r'data-calories="(\d+)"', body) or \
         re.search(r'估算卡路里\s*[：:]\s*(\d+)', body)
    if mk:
        kcal = int(mk.group(1))

    desc_raw = ''
    tail = body[body.find('</h1>'):] if '</h1>' in body else body
    for pm in re.finditer(r'(?is)<p[^>]*>(.*?)</p>', tail[:4000]):
        t = text_of(pm.group(1))
        if len(t) > 8 and '估算卡路里' not in t and '每份' not in t:
            desc_raw = t
            break

    ing_chunk = section(body, '计算') or section(body, '原料和工具')
    ings = [i for i in parse_ingredients(ing_chunk) if i['n'] not in FAKE_NAMES]
    mark_main(ings)

    steps, notes = parse_steps(section(body, '步骤'))
    NOPE = ('主页', 'Aiursoft', '贡献者', '社区内容', '图片', '目录', '上一篇', '下一篇')
    tips = []
    for t in lis(section(body, '补充说明')) + notes:
        t = t.strip()[:100]
        if len(t) < 5 or t in NOPE or t.startswith('http'):
            continue
        if t in tips:
            continue
        tips.append(t)
        if len(tips) >= 4:
            break

    return {
        'name': name, 'difficulty': diff, 'kcal_raw': kcal,
        'desc_raw': desc_raw, 'ingredients': ings,
        'steps': steps, 'tips': tips,
    }


# ----------------------------------------------------------------- 抓取主流程
def do_fetch():
    idx = {x['name']: x for x in json.load(io.open(INDEX_PATH, encoding='utf-8'))}
    out = []
    for cid, fname, prefix, cname, names in PLAN:
        seq = 0
        for nm in names:
            rec = idx.get(nm)
            if not rec:
                print('  ✗ 索引里没有:', nm)
                continue
            html, last_err = None, None
            for attempt in range(3):
                try:
                    html = fetch('%s/Recipes/Detail/%d' % (BASE, rec['detailId'])).decode('utf-8', 'ignore')
                    break
                except Exception as e:
                    last_err = e
                    time.sleep(1.2 * (attempt + 1))
            if html is None:
                print('  ✗ 抓取失败（已重试 3 次）:', nm, last_err)
                continue
            d = parse_detail(html)
            seq += 1
            d.update({
                'cid': cid, 'file': fname, 'category': cname, 'imgUrl': rec['img'],
                'detailId': rec['detailId'], 'id': '%s%02d' % (prefix, seq),
                'desc': clean_desc(d['desc_raw'], nm),
                'time': calc_time(d['desc_raw'], d['steps']),
            })
            d['kcal'] = calc_kcal(d['kcal_raw'], d['ingredients'])
            d['tags'] = calc_tags(nm, cid, d['time'], d['difficulty'])
            out.append(d)
            print('  %-12s 食材%2d 步骤%2d 贴士%d  %3d分 %4dkcal 难%d  %s' % (
                nm, len(d['ingredients']), len(d['steps']), len(d['tips']),
                d['time'], d['kcal'], d['difficulty'], '/'.join(d['tags'])))
            time.sleep(0.12)

    io.open(RAW_PATH, 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, indent=1))
    print('\n抓取完成：%d 道 → %s' % (len(out), RAW_PATH))
    return out


# ----------------------------------------------------------------- 下载压缩图片
def do_images(rows):
    from PIL import Image
    if not os.path.isdir(IMG_DIR):
        os.makedirs(IMG_DIR)

    for f in os.listdir(IMG_DIR):
        if f.lower().endswith(('.jpg', '.jpeg', '.webp', '.png')):
            os.remove(os.path.join(IMG_DIR, f))

    total = 0
    meta = {}
    for r in rows:
        dest = os.path.join(IMG_DIR, r['id'] + '.jpg')
        try:
            raw = fetch(r['imgUrl'])
            im = Image.open(io.BytesIO(raw)).convert('RGB')
            w, h = im.size
            if w > IMG_W:
                im = im.resize((IMG_W, int(round(h * IMG_W / float(w)))), Image.LANCZOS)
            im.save(dest, 'JPEG', quality=IMG_Q, optimize=True, progressive=True)
            size = os.path.getsize(dest)
            total += size
            meta[r['id']] = {'name': r['name'], 'file': r['id'] + '.jpg', 'kb': round(size / 1024.0, 1)}
        except Exception as e:
            print('  ✗ 图片失败 %s: %s' % (r['name'], e))
        time.sleep(0.1)

    io.open(META_PATH, 'w', encoding='utf-8').write(json.dumps(meta, ensure_ascii=False, indent=1))
    print('图片完成：%d 张，合计 %.0f KB（平均 %.1f KB）' % (
        len(meta), total / 1024.0, total / 1024.0 / max(1, len(meta))))


# ----------------------------------------------------------------- 生成 JS
def js_str(s):
    s = (s or '').replace('\\', '\\\\').replace("'", "\\'").replace('\n', ' ')
    return "'" + s + "'"


def fmt_num(v):
    if isinstance(v, float):
        v = round(v, 1)
        return str(int(v)) if v == int(v) else ('%.1f' % v)
    return str(v)


def gen_data_files(rows):
    heads = {
        'meat': '荤菜', 'veg': '素菜', 'fish': '水产', 'soup': '汤粥',
        'staple': '主食', 'breakfast': '早餐', 'dessert': '甜品饮品',
    }
    for cid, fname, prefix, cname, names in PLAN:
        group = [r for r in rows if r['file'] == fname]
        lines = []
        lines.append('/** %s（%d 道）——用量一律按 1 人份，页面按份数自动换算' % (heads[fname], len(group)))
        lines.append(' *  内容来源：HowToCook《程序员做饭指南》（Unlicense 公共领域），按本项目结构重排')
        lines.append(' *  由 tools/build_recipes.py 生成，改内容请改脚本后重跑，不要手改此文件 */')
        lines.append('export default [')
        for idx, r in enumerate(group):
            lines.append('  {')
            lines.append('    id: %s, name: %s, desc: %s, difficulty: %d, time: %d, kcal: %d,' % (
                js_str(r['id']), js_str(r['name']), js_str(r['desc']),
                r['difficulty'], r['time'], r['kcal']))
            tags = r['tags'] or ['家常']
            lines.append('    tags: [%s],' % ', '.join(js_str(t) for t in tags))
            lines.append('    ingredients: [')
            chunks = []
            for ing in r['ingredients']:
                seg = "{ n: %s, a: %s, u: %s%s }" % (
                    js_str(ing['n']), fmt_num(ing['a']), js_str(ing['u']),
                    ', main: 1' if ing.get('main') else '')
                chunks.append(seg)
            per = 3
            for i in range(0, len(chunks), per):
                lines.append('      ' + ', '.join(chunks[i:i + per]) + ',')
            if lines[-1].endswith('],'):
                lines[-1] = lines[-1][:-1] + '],'
            lines.append('    ],')
            lines.append('    steps: [')
            for st in r['steps']:
                seg = '{ t: %s%s }' % (js_str(st['t']),
                                       (', timer: %d' % st['timer']) if st.get('timer') else '')
                lines.append('      %s,' % seg)
            lines.append('    ],')
            lines.append('    tips: [%s]' % ', '.join(js_str(t) for t in r['tips']))
            lines.append('  }' + (',' if idx < len(group) - 1 else ''))
        lines.append(']')
        path = os.path.join(ROOT, 'common', 'recipes', fname + '.js')
        io.open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        print('  生成 %-22s %d 道' % ('common/recipes/%s.js' % fname, len(group)))


def gen_image_map(rows):
    lines = ['/**',
             ' * 菜谱 id → 本地真实菜品图（由 tools/build_recipes.py 生成，勿手改）',
             ' * 60 道菜全部有照片，分类插画只在图片缺失时兜底。',
             ' */',
             'export const IMAGE_MAP = {']
    for r in rows:
        lines.append("  %s: '/static/img/recipes/%s.jpg'," % (r['id'], r['id']))
    lines.append('}')
    io.open(os.path.join(ROOT, 'common', 'image-map.js'), 'w', encoding='utf-8').write(
        '\n'.join(lines) + '\n')
    print('  生成 %-22s %d 条' % ('common/image-map.js', len(rows)))


def main():
    if '--images' in sys.argv:
        rows = json.load(io.open(RAW_PATH, encoding='utf-8'))
        do_images(rows)
        return

    if '--images' in sys.argv:
        rows = json.load(io.open(RAW_PATH, encoding='utf-8'))
        do_images(rows)
        return

    if '--regen' in sys.argv:
        rows = json.load(io.open(RAW_PATH, encoding='utf-8'))
        gen_data_files(rows)
        gen_image_map(rows)
        print('已按现有 JSON 重新生成（未重新抓取）')
        return

    rows = do_fetch()
    if '--fetch-only' in sys.argv:
        return
    if len(rows) < 60:
        print('只有 %d 道，先补齐再生成' % len(rows))
    do_images(rows)
    gen_data_files(rows)
    gen_image_map(rows)
    print('\n全部完成')


if __name__ == '__main__':
    main()
