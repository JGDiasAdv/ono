B='/tmp/ono/interface_107/'
def sub(f,ps):
    s=open(f,encoding='utf-8').read()
    for a,b in ps:
        assert s.count(a)==1,(f,s.count(a),a); s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
sub(B+'ono.css',[(".abas{margin:-4px -4px calc(2*var(--e) - 8px)}",".abas{margin:-4px -4px calc(2*var(--e) - 4px)}"),
 (".tela:has(.av.grande) .contadores{display:none}",".tela:has(.av.grande) .contadores{display:none}.tela:has(.av.grande) .topo{margin-bottom:calc(1.5*var(--e))}[data-tela=aovivo] .lista{padding-bottom:0}.fila>div{flex-basis:140px}"),
 (".av strong{align-items:center;font-weight:400}",".av strong.rot{align-items:center;font-weight:400;font-size:11px;line-height:16.5px}")])
f='/tmp/ono_v1/testes/test_design.py'; s=open(f,encoding='utf-8').read()
a="if max(m[lado]) - min(m[lado]) > .06"; assert s.count(a)==1
open(f,'w',encoding='utf-8').write(s.replace(a,"if m[lado] and max(m[lado]) - min(m[lado]) > .06"))
sub(B+'ono.css',[(".fila>div{flex:0 1 168px}",".fila>div{flex:0 1 140px}"),(".fila>div{flex-basis:140px}","")])
