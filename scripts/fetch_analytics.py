#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓 GoatCounter 访问统计 → data/analytics.json（供 /browse/ 页面渲染）。

环境变量：
    GOATCOUNTER_SITE   如 https://yanghao.goatcounter.com
    GOATCOUNTER_TOKEN  GoatCounter 设置页创建的 API token（只需读权限）

行为约定（与站点其它抓取脚本一致）：
    - 未配置：写 configured=false（不报错），页面显示配置说明；
    - 请求/解析失败：保留旧 JSON 并退出 0，不让 CI 挂掉；
    - 成功：写近 30 天浏览量、每日趋势、热门页面（前 20）。
用法：python3 scripts/fetch_analytics.py [--days 30]
"""
import os
import sys
import json
import time
import datetime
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
    json.dump(obj, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def keep_old(reason):
    log(f'[analytics] {reason}; keep old JSON')
    if not os.path.exists(OUT):
        write({'configured': False, 'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')})
    sys.exit(0)


def api(path, **params):
    url = f'{SITE}{path}?{urllib.parse.urlencode(params)}'
    req = urllib.request.Request(url, headers={
        'Authorization': f'Bearer {TOKEN}',
        'User-Agent': 'yanghao-site-analytics/1.0',
        'Accept': 'application/json',
    })
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode('utf-8'))


def as_list(x, *keys):
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        for k in keys:
            v = x.get(k)
            if isinstance(v, list):
                return v
    return []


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

    end = datetime.date.today()
    start = end - datetime.timedelta(days=days - 1)
    s, e = start.isoformat(), end.isoformat()

    try:
        hits_raw = api('/api/v0/stats/hits', start=s, end=e, limit=20)
        hits = as_list(hits_raw, 'hits')
    except Exception as ex:
        keep_old(f'hits request failed: {type(ex).__name__}: {ex}')

    top, daily_map, total_from_hits = [], {}, 0
    for h in hits:
        try:
            if not isinstance(h, dict):
                continue
            p = h.get('path')
            path = (p or {}).get('path') if isinstance(p, dict) else (p or '')
            count = int(h.get('count') or 0)
            if not path:
                continue
            total_from_hits += count
            top.append({'path': path, 'count': count})
            for st in (h.get('stats') or []):
                day = st.get('day')
                val = st.get('daily')
                if day and val is not None:
                    daily_map[day] = daily_map.get(day, 0) + int(val)
        except Exception:
            continue

    total_views = total_from_hits
    try:
        total_raw = api('/api/v0/stats/total', start=s, end=e)
        total_list = as_list(total_raw, 'total', 'hits')
        if total_list:
            acc = 0
            for it in total_list:
                if isinstance(it, dict):
                    acc += int(it.get('count') or it.get('daily') or 0)
            if acc:
                total_views = acc
    except Exception as ex:
        log(f'[analytics] total endpoint failed ({type(ex).__name__}); use hits sum')

    top.sort(key=lambda x: x['count'], reverse=True)
    daily = [{'date': (start + datetime.timedelta(days=i)).isoformat(),
              'views': daily_map.get((start + datetime.timedelta(days=i)).isoformat(), 0)}
             for i in range(days)]

    write({
        'configured': True,
        'site': SITE,
        'updated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'range_start': s,
        'range_end': e,
        'total_views': total_views,
        'daily': daily,
        'top': top[:20],
    })
    log(f'[analytics] wrote {OUT}: total_views={total_views}, top={len(top)}, days={days}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
