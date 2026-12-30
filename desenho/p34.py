exec(open('/tmp/ono/n/p20.py').read().split("R, B =")[0])
sub('/tmp/ono_v1/ono/motor/robo_eproc.py', [('''                    if not self.preencher_senha(page, inst):
                        self.motivo =''', '''                    if self.preencher_senha(page, inst):
                        self.motivo = "a senha foi enviada, mas a tela seguinte não apareceu a tempo"
                    else:
                        self.motivo =''')])
sub('/tmp/ono_v1/testes/test_ono.py', [('K.preparar()\n', 'from ono import diagnostico as D  # noqa: E402\nD.acha_endereco = lambda host: True\nK.preparar()\n')])
sub('/tmp/ono_v1/testes/test_registro.py', [('if "favicon" not in u]) == 3, pedidas', 'if "favicon" not in u]) == 4, pedidas   # duas entradas, a limpeza e uma volta só')])
