# usuarios/context_processors.py

def dados_perfil(request):
    if request.user.is_authenticated:
        return {
            'perfil_logado': getattr(request.user, 'perfil_aluno', None),
            'atendente_logado': getattr(request.user, 'perfil_atendente', None),
            'tecnico_logado': getattr(request.user, 'perfil_tecnico', None),
            'professor_logado': getattr(request.user, 'perfil_professor', None)
        }
    return {
        'perfil_logado': None,
        'atendente_logado': None,
        'tecnico_logado': None,
        'professor_logado': None
    }