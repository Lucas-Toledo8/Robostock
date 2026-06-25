from django import template

register = template.Library()

@register.filter(name='formatar_cpf')
def formatar_cpf(valor):
    if not valor:
        return ""
    # Remove qualquer lixo que tenha sobrado e garante que tem 11 dígitos
    v = str(valor).replace('.', '').replace('-', '')
    if len(v) == 11:
        return f"{v[:3]}.{v[3:6]}.{v[6:9]}-{v[9:]}"
    return valor

@register.filter(name='formatar_telefone')
def formatar_telefone(valor):
    if not valor:
        return ""
    v = str(valor).replace('(', '').replace(')', '').replace('-', '').replace(' ', '')
    # Formato (XX) XXXXX-XXXX ou (XX) XXXX-XXXX
    if len(v) == 11:
        return f"({v[:2]}) {v[2:7]}-{v[7:]}"
    elif len(v) == 10:
        return f"({v[:2]}) {v[2:6]}-{v[6:]}"
    return valor