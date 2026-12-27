#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓 GoatCounter 访问统计 → data/analytics.json（供 /browse/ 页面渲染）。

环境变量：
    GOATCOUNTER_SITE   如 https://yanghao.goatcounter.com
    GOATCOUNTER_TOKEN  GoatCounter 设置页创建的 API token（读统计即可）

实测要点（2026-11-30，yanghao 站点）：
    - GET /api/v0/stats/total?start=YYYY-MM-DD&end=YYYY-MM-DD
      → {"total": N, "stats": [{"day": "...", "hourly": [..24..]}]}
      **end 是排他的**（要含今天，end 传明天）；默认不带参数只给最近 9 天。
    - GET /api/v0/stats/hits?limit=50
      → {"hits": [{"path": "/x", "count": N, "title": "...", "stats": [...]}]}
      path 是字符串（不是对象），title 可直接用。
行为约定：未配置写 configured=false；请求失败保留旧 JSON 并退出 0，不让 CI 挂掉。
"""
import os
import sys
import json
import time
import datetime
import ssl
import urllib.request
import urllib.parse

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'analytics.json')
SITE = (os.environ.get('GOATCOUNTER_SITE') or '').rstrip('/')
TOKEN = (os.environ.get('GOATCOUNTER_TOKEN') or '').strip()


def log(*a):
    print(*a, flush=True)


def write(obj):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)   # 原子替换：写一半崩了不留半个 JSON


def keep_old(reason):
    log(f'[analytics] {reason}; keep old JSON')
    if not os.path.exists(OUT):
        write({'configured': False, 'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')})
    sys.exit(0)


# 本机时钟比证书签发/有效期靠后（2026 年），证书校验会失败；这是统计接口的只读
# 计数，和项目里其它抓取脚本一样用非校验证书上下文，代理跟随环境变量。
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE
_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler(urllib.request.getproxies()),
    urllib.request.HTTPSHandler(context=_CTX),
)


def api(path, **params):
    url = f'{SITE}{path}'
    if params:
        url += '?' + urllib.parse.urlencode(params)
    last = None
    for attempt in range(3):
        req = urllib.request.Request(url, headers={
            'Authorization': f'Bearer {TOKEN}',
            'User-Agent': 'yanghao-site-analytics/1.0',
            'Accept': 'application/json',
        })
        try:
            with _OPENER.open(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as ex:
            last = ex
            time.sleep(1 + attempt)
    raise last


def day_sum(entry):
    """stats[] 里的一天：hourly 数组求和。"""
    try:
        return int(sum(entry.get('hourly') or []))
    except Exception:
        return 0


def main():
    days = 30
    if '--days' in sys.argv:
        try:
            days = int(sys.argv[sys.argv.index('--days') + 1])
        except Exception:
            pass

    if not SITE or not TOKEN:
        write({'configured': False,
               'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
               'note': 'set GOATCOUNTER_SITE / GOATCOUNTER_TOKEN to enable'})
        log('[analytics] not configured (missing SITE or TOKEN)')
        return 0

    today = datetime.date.today()
    start = today - datetime.timedelta(days=days - 1)
    end_exclusive = today + datetime.timedelta(days=1)
    s, e = start.isoformat(), end_exclusive.isoformat()

    try:
        total_raw = api('/api/v0/stats/total', start=s, end=e)
        hits_raw = api('/api/v0/stats/hits', start=s, end=e, limit=200)
    except Exception as ex:
        keep_old(f'request failed: {type(ex).__name__}: {ex}')

    daily_map = {}
    for st in (total_raw.get('stats') or []):
        d = st.get('day')
        if d:
            daily_map[d] = daily_map.get(d, 0) + day_sum(st)

    top = []
    for h in (hits_raw.get('hits') or []):
        if not isinstance(h, dict):
            continue
        path = h.get('path')
        if isinstance(path, dict):
            path = path.get('path')
        if not path:
            continue
        top.append({
            'path': path,
            'count': int(h.get('count') or 0),
            'title': (h.get('title') or '').split(' | ')[0],
            'daily': {st.get('day'): day_sum(st) for st in (h.get('stats') or []) if st.get('day')},
        })
    top.sort(key=lambda x: x['count'], reverse=True)
    pages = {t['path']: t['count'] for t in top}

    total_views = int(total_raw.get('total') or 0)
    if not total_views:
        total_views = sum(daily_map.values())

    daily = [{'date': (start + datetime.timedelta(days=i)).isoformat(),
              'views': daily_map.get((start + datetime.timedelta(days=i)).isoformat(), 0)}
             for i in range(days)]

    write({
        'configured': True,
        'site': SITE,
        'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'range_start': s,
        'range_end': today.isoformat(),
        'total_views': total_views,
        'daily': daily,
        'top': top[:20],
        'pages': pages,
    })
    log(f'[analytics] wrote {OUT}: total_views={total_views}, top={len(top)}, days={days}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
