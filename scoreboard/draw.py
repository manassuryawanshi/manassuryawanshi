"""Draws the contribution graph as a game of cricket. Python only, nothing to install.

    python scoreboard/draw.py            asks GitHub for the last year (needs GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER)
    python scoreboard/draw.py days.json 2026-12-23   uses a saved list: [["2026-12-11", 2], ...] and the day to end on
"""
import json, os, sys, urllib.request
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
INK, RED, BASE = '#111214', '#df1020', '#e9ebee'
W, H, LEFT, TOP, PITCH = 1200, 700, 54, 258, 20.6
MOST = 40  # shortcut: only the 40 busiest days are hit one by one; raise it if a loop longer than 40 seconds is fine


def fetch(user, token):
    q = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
    r = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q, 'variables': {'u': user}}).encode(), {'Authorization': f'Bearer {token}'})
    answer = json.load(urllib.request.urlopen(r, timeout=30))
    if answer.get('errors'): sys.exit(f"GitHub said: {answer['errors']}")
    return [(d['date'], d['contributionCount']) for w in answer['data']['user']['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]


def draw(days, today):
    letters = json.loads((HERE / 'letters.json').read_text())
    count = {date.fromisoformat(d): n for d, n in days}
    first = today - timedelta(days=364)
    first -= timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
    span = [first + timedelta(days=i) for i in range((today - first).days + 1)]
    active = [d for d in span if count.get(d)]
    total, best = sum(count.get(d, 0) for d in span), max(count.get(d, 0) for d in span) or 1
    at = lambda d: (LEFT + (d - first).days // 7 * PITCH + PITCH / 2, TOP + (d - first).days % 7 * PITCH + PITCH / 2)
    size = lambda n: 8 + 11 * (n / best) ** .5  # a busier day is a bigger square

    hit = sorted(sorted(active, key=lambda d: -count[d])[:MOST])
    leg, start, rest = .42, 1.0, 3.6
    T = start + len(hit) * 2 * leg + rest
    pc = lambda t: f'{max(0, min(t / T * 100, 100)):.2f}%'
    css, grid, rings, scores, ball, bat = [], [], [], [], [], []
    ground = TOP + 7 * PITCH + 112  # where the bat meets the ball

    for d in span:
        x, y = at(d)
        if not count.get(d):
            grid.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6"/>')
        elif d not in hit:
            s = size(count[d])
            grid.append(f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{INK}"/>')

    points = [at(d) for d in hit]
    meet = [(p[0] + points[max(i - 1, 0)][0]) / 2 for i, p in enumerate(points)]  # the bat waits halfway between two squares
    run = 0
    if hit:
        ball.append(f'0%{{transform:translate({meet[0] - 260:.0f}px,{ground - 330:.0f}px);opacity:0}}{pc(.1)}{{opacity:1}}')
        bat.append(f'0%{{transform:translate({meet[0]:.0f}px,0)}}')
    for i, (d, (x, y)) in enumerate(zip(hit, points)):
        t0 = start + i * 2 * leg
        t, s, end = t0 + leg, size(count[d]), T - 1.3 + .9 * i / len(hit)
        run += count[d]
        ball.append(f'{pc(t0)}{{transform:translate({meet[i]:.0f}px,{ground:.0f}px);animation-timing-function:cubic-bezier(.2,.6,.6,1)}}{pc(t)}{{transform:translate({x:.0f}px,{y:.0f}px);opacity:1;animation-timing-function:cubic-bezier(.4,0,.8,.4)}}')
        bat.append(f'{pc(t0 - .02)}{{transform:translate({meet[i]:.0f}px,0)}}{pc(t0 + .07)}{{transform:translate({meet[i]:.0f}px,-10px)}}{pc(t0 + .2)}{{transform:translate({meet[i]:.0f}px,0)}}')
        css.append(f'.d{i}{{animation:d{i} {T:.2f}s linear infinite}}@keyframes d{i}{{0%,{pc(t)}{{transform:none;fill:{INK}}}{pc(t + .05)}{{transform:scale(1.7);fill:{RED}}}{pc(t + .22)},{pc(end)}{{transform:scale(0);fill:{RED}}}{pc(end + .3)},100%{{transform:none;fill:{INK}}}}}'
                   f'.r{i}{{animation:r{i} {T:.2f}s linear infinite}}@keyframes r{i}{{0%,{pc(t)}{{transform:scale(.1);opacity:0}}{pc(t + .02)}{{opacity:1}}{pc(t + .45)},100%{{transform:none;opacity:0}}}}')
        grid.append(f'<rect class="h d{i}" x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" fill="{INK}"/>')
        rings.append(f'<circle class="h r{i}" cx="{x:.1f}" cy="{y:.1f}" r="{16 + s * 1.3:.0f}" fill="none" stroke="{RED}" stroke-width="4" opacity="0"/>')
        if i < len(hit) - 1: scores.append((run, t, t + 2 * leg))
    if hit:  # the last ball is hit out of the ground
        t = start + len(hit) * 2 * leg
        ball.append(f'{pc(t)}{{transform:translate(600px,{ground:.0f}px);opacity:1;animation-timing-function:cubic-bezier(.2,.5,.6,1)}}{pc(t + .9)}{{transform:translate(1010px,-60px) scale(3);opacity:1}}{pc(t + .95)},100%{{transform:translate(1010px,-60px);opacity:0}}')
        bat.append(f'{pc(t - .02)}{{transform:translate(600px,0)}}{pc(t + .1)}{{transform:translate(600px,-18px)}}{pc(t + .8)},100%{{transform:translate(600px,0)}}')
        done = start + (len(hit) * 2 - 1) * leg
        css.append(f'.ball{{animation:ball {T:.2f}s linear infinite}}@keyframes ball{{{"".join(ball)}}}.bat{{animation:bat {T:.2f}s ease-in-out infinite}}@keyframes bat{{{"".join(bat)}}}'
                   f'.end{{animation:end {T:.2f}s linear infinite}}@keyframes end{{0%,{pc(done)}{{opacity:0}}{pc(done + .01)},100%{{opacity:1}}}}')
        scores.insert(0, (0, 0, start + leg))

    def number(n):
        x, out = 0, ''
        for ch in str(n):
            wide, path = letters[ch]
            out += f'<path transform="translate({x:.1f} 0)" d="{path}"/>'
            x += wide
        return out, x
    board = ''
    for i, (n, a, b) in enumerate(scores):
        board += f'<g class="n{i}" opacity="0">{number(n)[0]}</g>'
        before = f'0%,{pc(a)}{{opacity:0}}{pc(a + .01)},' if a else '0%,'
        css.append(f'.n{i}{{animation:n{i} {T:.2f}s linear infinite}}@keyframes n{i}{{{before}{pc(b)}{{opacity:1}}{pc(b + .01)},100%{{opacity:0}}}}')
    last, wide = number(total)
    board += f'<g class="end">{last}<path fill="{RED}" transform="translate({wide + 30:.0f} 0)" d="{letters["not out"][1]}"/></g>'

    label = f'{total} contributions in the last year, drawn as a cricket score. A red ball hits every day that has one. Your turn to bat.'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}"><title>{label}</title>'
            f'<style>.play{{transform-origin:212px 40px;animation:play 2s ease-in-out infinite}}@keyframes play{{50%{{transform:scale(1.04)}}}}.h{{transform-box:fill-box;transform-origin:center}}{"".join(css)}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<rect width="{W}" height="{H}" fill="{BASE}"/><g fill="{INK}" transform="translate({LEFT} 200)">{board}</g><g transform="translate(1146 92)">{letters["say"][1]}</g>'
            f'<g fill="#adb3bc">{"".join(grid)}</g>{"".join(rings)}'
            f'<g class="bat" transform="translate(600 0)"><g transform="translate(0 {ground + 23:.0f})"><rect x="-70" y="-10" width="140" height="26" rx="8" fill="#b97a2e"/><rect x="-70" y="-10" width="140" height="10" rx="5" fill="#e0a758"/><rect x="68" y="-4" width="58" height="12" rx="6" fill="{INK}"/></g></g>'
            f'<g class="ball" transform="translate(600 {ground:.0f})"><circle r="14" fill="{RED}"/><path d="M-9 -9Q2 0 -9 9M-4 -12Q7 0 -4 12" fill="none" stroke="#fff" stroke-width="1.6"/></g>'
            f'<g transform="translate({LEFT} 588)"><g class="play"><rect width="424" height="80" rx="40" fill="{RED}"/><path d="M40 21v38l32 -19z" fill="#fff"/><g transform="translate(94 53.5)">{letters["play"][1]}</g></g></g></svg>')


if __name__ == '__main__':
    if len(sys.argv) > 2: days, today = json.loads(Path(sys.argv[1]).read_text()), date.fromisoformat(sys.argv[2])
    else:
        days = fetch(os.environ['GITHUB_REPOSITORY_OWNER'], os.environ['GITHUB_TOKEN'])
        today = date.fromisoformat(max(d for d, _ in days))
    out = HERE.parent / 'assets' / 'scoreboard.svg'
    out.write_text(draw(days, today))
    print(out, out.stat().st_size // 1024, 'KB')
