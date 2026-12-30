"""Desenho do óculos O-N-O, só por conta. Unidade: raio da lente = 15.
   Tudo é espelhado em relação ao eixo do nariz (x = 0) e centrado em y = 0. A irregularidade do lápis tem média zero e
   só usa harmônicos de 3 para cima: ela não desloca nem inclina o desenho. Não há filtro (era o que engasgava): são só caminhos."""
import math, random
R, X = 15, 20              # raio e centro das lentes: a folga entre elas é 2*(X-R) = 10
W, F = 2.2, 1.3            # traço forte e traço fino
IR, DX, DY = 7.6, 4.8, 1.8 # raio da íris e passeio do olhar
ES = 10.6                  # alcance da estrela
STAR = "M0 -66 C 4 -12, 12 -4, 66 0 C 12 4, 4 12, 0 66 C -4 12, -12 4, -66 0 C -12 -4, -4 -12, 0 -66 Z"
n = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.').replace('-0.', '-.').lstrip('0') if abs(v) >= .005 else '0'
def curva(ps, fecha=False, sem=0, grao=.075, cada=.75):
    """Catmull-Rom pelos pontos, amostrada bem de perto, com o grão do lápis na borda. As pontas não saem do lugar."""
    N = len(ps); g = (lambda i: ps[i % N]) if fecha else (lambda i: ps[max(0, min(N - 1, i))]); q = random.Random(sem); fora = []
    for i in range(N if fecha else N - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2); m = max(1, round(math.dist(b, c) / cada))
        for k in range(m):
            t = k / m; fora.append(tuple(.5 * (2 * b[z] + (c[z] - a[z]) * t + (2 * a[z] - 5 * b[z] + 4 * c[z] - e[z]) * t * t + (3 * b[z] - a[z] - 3 * c[z] + e[z]) * t ** 3) for z in (0, 1)))
    if not fecha: fora.append(ps[-1])
    fim = len(fora) - 1; pt = lambda k, x, y: (x, y) if k in (0, fim) else (x + q.uniform(-grao, grao), y + q.uniform(-grao, grao))
    return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in (pt(k, *v) for k, v in enumerate(fora))) + ('Z' if fecha else '')
def anel(r, amp, sem, ini=math.pi, passos=40, hs=(3, 5, 7, 9, 12, 16)):   # começa no lado do nariz (ini) para o traço ser escrito a partir dali
    q = random.Random(sem); hs = [(k, q.uniform(.4, 1) / k ** .5, q.uniform(0, 6.283)) for k in hs]
    s = sum(a for _, a, _ in hs)
    return curva([((r + amp * sum(a * math.sin(k * t + f) for k, a, f in hs) / s * 2) * math.cos(t), (r + amp * sum(a * math.sin(k * t + f) for k, a, f in hs) / s * 2) * math.sin(t))
                  for t in (ini + i * 2 * math.pi / passos for i in range(passos))], True, sem)
def risco(pts, amp, sem):             # traço aberto: as pontas ficam no lugar exato, só o meio oscila
    q = random.Random(sem); L = len(pts) - 1
    return curva([(x + (q.uniform(-amp, amp) if 0 < i < L else 0), y + (q.uniform(-amp, amp) if 0 < i < L else 0)) for i, (x, y) in enumerate(pts)], sem=sem)
def reta(a, b, m=4): return [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m + 1)]
def hachura(v=0):
    o = ''; ang = math.radians(-52); ux, uy = math.cos(ang), math.sin(ang)
    for k in range(-2, 3):
        p = k * 2.7; m = math.sqrt((IR - .3) ** 2 - p * p); c = (-uy * p, ux * p)
        o += risco(reta((c[0] - ux * m, c[1] - uy * m), (c[0] + ux * m, c[1] + uy * m)), .2, v + 40 + k)
    return o
def oculos(brilho=True, quadros=3):
    """O traço treme como no olho da Liz: três versões do mesmo traço, trocadas a cada 0,14 s. Só a borda muda:
       centro, tamanho e pontos de encaixe são os mesmos nas três, e o lado esquerdo é o espelho do direito em cada uma."""
    p = lambda d, w, c='': f'<path{f" class={chr(34)}{c}{chr(34)}" if c else ""} pathLength="1" d="{d}" stroke-width="{w}"/>'
    vivo = lambda f: ''.join(f'<g class="q q{v}">{f(v * 100)}</g>' for v in range(quadros))
    aro = vivo(lambda v: p(anel(R, .2, v + 1), W) + p(anel(R, .42, v + 2), F))
    dobra = vivo(lambda v: p(risco([(13.1, -7.3), (15, -8.5), (17, -9.1), (19.6, -9.1), (19.5, -7), (19.3, -5)], .2, v + 5), W) + p(risco([(19.3, -5), (19.1, -1.6), (18.5, 1.8), (17.4, 5)], .24, v + 6), F, 'haste'))
    iris = vivo(lambda v: p(anel(IR, .19, v + 7, hs=(3, 4, 5, 7)), F) + f'<path d="{hachura(v)}" stroke-width=".62"/><path class="pupila" d="{anel(2.9, .16, v + 9, passos=16, hs=(3, 4))}"/>')
    ene = vivo(lambda v: p(risco([(-5.2, -3.7), (-4, -4.6), (-2.4, -4.8)], .12, v + 1), 1.5) + p(risco(reta((-2.4, 4.8), (-2.4, -4.8), 3) + reta((-2.4, -4.8), (2.4, 4.8), 3)[1:] + reta((2.4, 4.8), (2.4, -4.8), 3)[1:], .17, v + 2), 1.5) + p(risco([(2.4, -4.8), (4, -4.6), (5.2, -3.7)], .12, v + 3), 1.5))
    lado = lambda s, nome: f'<g class="lente {nome}" transform="translate({s * X} 0) scale({s} 1)"><circle class="papel" r="{R}"/><g class="traco aro">{aro}</g><g class="traco dobra">{dobra}</g></g>'
    olho = lambda s: f'''<g transform="translate({s * X} 0)"><g class="olhar"><g class="abre"><g class="traco">{iris}</g>{'<circle class="ponto" cx="-2.9" cy="-3.1" r="1" stroke-width=".55"/>' if brilho else ''}<path class="estrela" transform="scale({ES / 66:.4f})" d="{STAR}"/></g></g></g>'''
    return lado(-1, 'esq') + lado(1, 'dir') + olho(-1) + olho(1) + f'<g class="traco ene">{ene}</g>'
# caixa do desenho: a ponta do traço encosta exatamente na borda
MX = X + 19.6 + W / 2 + .2; MY = R + W / 2 + .3

def linear(quadros=None):
    """Tema padrão: a mesma peça sem mão nenhuma. Um traço só (2), círculos exatos, cantos de raio 2 e as pernas do "N" encostadas nos aros.
       A lente cheia, a íris escura, o ponto de luz e a estrela são os do olho liso da Liz."""
    w = 2; x = MX - X - w / 2; perna = (X - R) - w / 2 - .9 + .15; topo = 7
    p = lambda d, e=w: f'<path pathLength="1" d="{d}" stroke-width="{e:g}"/>'
    lado = lambda s: f'<g transform="translate({s * X} 0) scale({s} 1)"><circle class="cheio" r="{R}"/><g class="traco aro">{p(f"M{-R} 0A{R} {R} 0 1 1 {R} 0A{R} {R} 0 1 1 {-R} 0Z")}</g><g class="traco dobra">{p(f"M{(R * R - topo * topo) ** .5:.2f} {-topo}H{x - 2:.2f}A2 2 0 0 1 {x:.2f} {2 - topo}V5")}</g></g>'
    olho = lambda s: f'<g transform="translate({s * X} 0)"><g class="olhar"><g class="abre"><circle class="iris" r="8"/><circle class="luz" cx="-3.1" cy="-3.1" r="1.4"/><path class="estrela" transform="scale({14 / 66:.4f})" d="{STAR}"/></g></g></g>'
    n_ = f'<g class="traco ene">{p(f"M{-perna:.2f} 4.8V-4.8L{perna:.2f} 4.8V-4.8", 1.8)}</g>'
    return lado(-1) + lado(1) + olho(-1) + olho(1) + n_
