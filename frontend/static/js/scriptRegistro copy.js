
document.addEventListener('DOMContentLoaded', function() {
    const form = document.querySelector('form');
    const overlay = document.getElementById('overlay-processando');
    const inputCPF = document.getElementById('cpf');
    const inputTelefone = document.getElementById('id_telefone');
    const pass1 = document.getElementById('id_password');
    const pass2 = document.getElementById('id_password_confirm');


    // Define a data máxima permitida (Hoje - 12 anos)
    const hoje = new Date();
    const dataLimite = new Date(hoje.getFullYear() - 12, hoje.getMonth(), hoje.getDate());
    
    // Formata para o padrão YYYY-MM-DD que o input date aceita
    const dataFormatada = dataLimite.toISOString().split('T')[0];
    document.getElementById('data_nascimento').setAttribute('max', dataFormatada);

    // --- 1. FUNÇÃO DO OLHINHO (MOSTRAR SENHA) ---
    document.querySelectorAll('.btn-toggle-pass').forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const input = document.querySelector(targetId);
            const icon = this.querySelector('i');
            
            if (input.type === 'password') {
                input.type = 'text';
                icon.classList.replace('bi-eye-slash', 'bi-eye');
            } else {
                input.type = 'password';
                icon.classList.replace('bi-eye', 'bi-eye-slash');
            }
        });
    });

    // --- 2. VALIDAÇÃO DE SENHAS IGUAIS (CORES) ---
    function validarSenhas() {
        if (pass2.value.length > 0) {
            if (pass1.value === pass2.value) {
                pass2.classList.remove('is-invalid');
                pass2.classList.add('is-valid'); // Verde
                if (document.getElementById('avisoPasswordConfirm')) {
                    document.getElementById('avisoPasswordConfirm').style.display = 'none';
                }
            } else {
                pass2.classList.remove('is-valid');
                pass2.classList.add('is-invalid'); // Vermelho
                if (document.getElementById('avisoPasswordConfirm')) {
                    document.getElementById('avisoPasswordConfirm').style.display = 'block';
                }
            }
        
        } else {
            // Enquanto não termina de digitar, remove as cores de validação
            this.classList.remove('is-valid', 'is-invalid');
            if (document.getElementById('avisoPasswordConfirm')) {
                document.getElementById('avisoPasswordConfirm').style.display = 'none';
            }
        }
    }
    pass1.addEventListener('input', validarSenhas);
    pass2.addEventListener('input', validarSenhas);



    // --- 3. MÁSCARA E VALIDAÇÃO DE CPF (CORES) ---
    // --- VALIDAÇÃO VISUAL DE CPF ---
    inputCPF.addEventListener('input', function(e) {
        // 1. Aplica a máscara enquanto digita
        let v = e.target.value.replace(/\D/g, '');
        v = v.replace(/(\d{3})(\d)/, '$1.$2');
        v = v.replace(/(\d{3})(\d)/, '$1.$2');
        v = v.replace(/(\d{3})(\d{1,2})$/, '$1-$2');
        e.target.value = v;

        const errorSmall = document.getElementById('cpf-error');
        const avisoSmall = document.getElementById('avisoCpf');

        // 2. Só valida a cor quando atingir o tamanho completo (14 caracteres com máscara)
        if (v.length === 14) {
            let cpfLimpo = v.replace(/\D/g, '');
            
            if (validarMatematicaCPF(cpfLimpo)) {
                // CPF Válido: Borda Verde
                this.classList.remove('is-invalid');
                this.classList.add('is-valid');
                if (errorSmall) errorSmall.style.display = 'none';
                if (avisoSmall) avisoSmall.style.display = 'none';
            } else {
                // CPF Inválido: Borda Vermelha
                this.classList.remove('is-valid');
                this.classList.add('is-invalid');
                if (errorSmall) errorSmall.style.display = 'block';
                if (avisoSmall) avisoSmall.style.display = 'none';
            }
        } else {
            // Enquanto não termina de digitar, remove as cores de validação
            this.classList.remove('is-valid', 'is-invalid');
            if (errorSmall) errorSmall.style.display = 'none';
            if (avisoSmall) avisoSmall.style.display = 'block';
        }
    });

    // A função matemática que faz o cálculo dos dígitos verificadores
    function validarMatematicaCPF(cpf) {
        if (cpf.length !== 11 || !!cpf.match(/(\d)\1{10}/)) return false;
        let soma = 0, resto;
        for (let i = 1; i <= 9; i++) soma += parseInt(cpf.substring(i-1, i)) * (11 - i);
        resto = (soma * 10) % 11;
        if ((resto == 10) || (resto == 11)) resto = 0;
        if (resto != parseInt(cpf.substring(9, 10))) return false;
        soma = 0;
        for (let i = 1; i <= 10; i++) soma += parseInt(cpf.substring(i-1, i)) * (12 - i);
        resto = (soma * 10) % 11;
        if ((resto == 10) || (resto == 11)) resto = 0;
        return resto == parseInt(cpf.substring(10, 11));
    }
    
    // --- 4. MÁSCARA DE TELEFONE ---
    inputTelefone.addEventListener('input', function(e) {
        let x = e.target.value.replace(/\D/g, '').match(/(\d{0,2})(\d{0,5})(\d{0,4})/);
        e.target.value = !x[2] ? x[1] : '(' + x[1] + ') ' + x[2] + (x[3] ? '-' + x[3] : '');
    });

    
});




// Substitua a lógica de submissão por esta:
document.getElementById('form-registro').addEventListener('submit', function(e) {
    // 1. IMPORTANTE: Impede o envio imediato para o Django
    e.preventDefault(); 

    // 2. Validações de Segurança (Senhas e CPF)
    const pass1 = document.getElementById('id_password');
    const pass2 = document.getElementById('id_password_confirm');
    
    

    // 3. ATIVA O OVERLAY (Agora ele vai ficar travado na tela)
    const overlay = document.getElementById('overlay-processando');
    overlay.classList.add('ativo'); // Usa a classe que você criou no CSS
    
    const btn = document.getElementById('btn-registrar');
    if(btn) btn.disabled = true;

    // 4. ORGANIZAÇÃO (Limpa as máscaras antes do delay)
    const inputCPF = document.getElementById('cpf');
    const inputTelefone = document.getElementById('id_telefone');
    inputCPF.value = inputCPF.value.replace(/\D/g, '');
    inputTelefone.value = inputTelefone.value.replace(/\D/g, '');

    // 5. O DELAY DE 3 SEGUNDOS NO FRONTEND
    setTimeout(() => {
        // Após 3 segundos, envia o formulário programaticamente
        this.submit(); 
    }, 3000); 
});
