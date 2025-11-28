import json
import os
from datetime import datetime

class Colaborador:
    def __init__(self, nome="", cpf="", nascimento="", sexo="", estado_civil="",
             endereco="", numero="", complemento="", bairro="", cidade="",
             estado="", cep="", telefone="", email="", cargo="", setor="",
             salario="", data_admissao="", data_rescisao="", ativo=True, codigo=None,
             rg="", orgao_expedidor="", nacionalidade="", profissao="",
             departamento="", nit="", login="", senha="123456",
             dependentes=0, salario_familia=False, salario_familia_valor=0.0,
             vt_passagens=0, vt_valor=0.0, va=False, va_valor=0.0,
             insalubridade=0.0, periculosidade=0.0, pensao_alimenticia=0.0,
             nivel_acesso="", tempo_empresa="", funcao=""):
        self.nome = nome.upper() if nome else ""
        self.cpf = cpf
        self.nascimento = nascimento
        self.sexo = sexo
        self.estado_civil = estado_civil
        self.endereco = endereco
        self.numero = numero
        self.complemento = complemento
        self.bairro = bairro
        self.cidade = cidade
        self.estado = estado
        self.cep = cep
        self.telefone = telefone
        self.email = email
        self.cargo = cargo
        self.funcao = funcao.upper() if funcao else ""
        self.setor = setor
        self.salario = salario
        self.data_admissao = data_admissao
        self.data_rescisao = data_rescisao
        self.ativo = ativo
        self.codigo = codigo or self.gerar_codigo()  # Código único que serve como matrícula
        self.rg = rg
        self.orgao_expedidor = orgao_expedidor
        self.nacionalidade = nacionalidade
        self.profissao = profissao
        self.departamento = departamento
        self.nit = nit
        self.login = login
        self.senha = senha
        
        # Novos campos RH
        self.dependentes = dependentes
        self.salario_familia = salario_familia
        self.salario_familia_valor = salario_familia_valor
        self.vt_passagens = vt_passagens
        self.vt_valor = vt_valor
        self.va = va
        self.va_valor = va_valor
        self.insalubridade = insalubridade
        self.periculosidade = periculosidade
        self.pensao_alimenticia = pensao_alimenticia
        
        # Se nivel_acesso não foi fornecido, calcular automaticamente
        self.nivel_acesso = nivel_acesso if nivel_acesso else self.definir_nivel_acesso()
        self.data_cadastro = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    def carregar_todos_dados(self):
        """Método auxiliar para carregar dados sem criar instâncias"""
        arquivo = 'data/colaboradores.json'
        if not os.path.exists(arquivo):
            return []
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def definir_nivel_acesso(self):
        """Define o nível de acesso baseado no cargo"""
        cargo_lower = self.cargo.lower() if self.cargo else ""
        
        # Verificar se contém as palavras-chave (mais flexível)
        if 'diretor' in cargo_lower or 'assistente de diretoria' in cargo_lower:
            return 'manager'
        elif 'líder' in cargo_lower or 'lider' in cargo_lower:
            return 'admin'
        elif 'colaborador' in cargo_lower:
            return 'user'
        else:
            return 'user'
    
    def resetar_senha(self):
        """Reseta a senha para o padrão"""
        self.senha = "123456"
        return self.senha
    
    def gerar_codigo(self):
        """Gera um código único para o colaborador no formato MCH0001"""
        colaboradores = Colaborador.carregar_todos()
        
        if colaboradores:
            # Extrai os números dos códigos existentes (removendo o prefixo MCH)
            codigos_numericos = []
            for colab_data in colaboradores:
                codigo = colab_data.get('codigo', '')
                if codigo and codigo.startswith('MCH'):
                    try:
                        numero = int(codigo[3:])  # Remove 'MCH' e converte para int
                        codigos_numericos.append(numero)
                    except (ValueError, TypeError):
                        continue
            
            if codigos_numericos:
                maior_id = max(codigos_numericos)
                novo_id = maior_id + 1
            else:
                novo_id = 1
        else:
            novo_id = 1
        
        return f"MCH{novo_id:04d}"
    
    def calcular_idade(self):
        """Calcula a idade baseada na data de nascimento"""
        if not self.nascimento:
            return ""
        
        try:
            nascimento_dt = datetime.strptime(self.nascimento, "%d/%m/%Y")
            hoje = datetime.now()
            idade = hoje.year - nascimento_dt.year
            
            # Ajusta se ainda não fez aniversário este ano
            if hoje.month < nascimento_dt.month or (hoje.month == nascimento_dt.month and hoje.day < nascimento_dt.day):
                idade -= 1
            
            return str(idade)
        except ValueError:
            return ""
    
    def calcular_tempo_empresa(self):
        """Calcula o tempo de empresa baseado na data de admissão e, se houver, na data de rescisão"""
        if not self.data_admissao:
            return ""
        try:
            admissao_dt = datetime.strptime(self.data_admissao, "%d/%m/%Y")
            fim_dt = datetime.now()
            if getattr(self, "data_rescisao", ""):
                try:
                    fim_dt = datetime.strptime(self.data_rescisao, "%d/%m/%Y")
                except ValueError:
                    fim_dt = datetime.now()

            # Se a data fim for anterior à admissão, considerar menos de 1 mês
            if fim_dt < admissao_dt:
                return "Menos de 1 mês"

            anos = fim_dt.year - admissao_dt.year
            meses = fim_dt.month - admissao_dt.month

            if meses < 0:
                anos -= 1
                meses += 12

            if anos > 0 and meses > 0:
                return f"{anos} ano(s) e {meses} mês(es)"
            elif anos > 0:
                return f"{anos} ano(s)"
            elif meses > 0:
                return f"{meses} mês(es)"
            else:
                return "Menos de 1 mês"
        except ValueError:
            return ""
    
    def to_dict(self):
        return {
            'nome': self.nome,
            'cpf': self.cpf,
            'nascimento': self.nascimento,
            'sexo': self.sexo,
            'estado_civil': self.estado_civil,
            'endereco': self.endereco,
            'numero': self.numero,
            'complemento': self.complemento,
            'bairro': self.bairro,
            'cidade': self.cidade,
            'estado': self.estado,
            'cep': self.cep,
            'telefone': self.telefone,
            'email': self.email,
            'cargo': self.cargo,
            'funcao': self.funcao,
            'setor': self.setor,
            'salario': self.salario,
            'data_admissao': self.data_admissao,
            'data_rescisao': getattr(self, 'data_rescisao', ''),
            'ativo': self.ativo,
            'codigo': self.codigo,
            'rg': self.rg,
            'orgao_expedidor': self.orgao_expedidor,
            'nacionalidade': self.nacionalidade,
            'profissao': self.profissao,
            'departamento': self.departamento,
            'nit': self.nit,
            'login': self.login,
            'senha': self.senha,
            'nivel_acesso': self.nivel_acesso,
            'data_cadastro': self.data_cadastro,
            'idade': self.calcular_idade(),
            'tempo_empresa': self.calcular_tempo_empresa(),
            
            # Novos campos RH
            'dependentes': self.dependentes,
            'salario_familia': self.salario_familia,
            'salario_familia_valor': self.salario_familia_valor,
            'vt_passagens': self.vt_passagens,
            'vt_valor': self.vt_valor,
            'va': self.va,
            'va_valor': self.va_valor,
            'insalubridade': self.insalubridade,
            'periculosidade': self.periculosidade,
            'pensao_alimenticia': self.pensao_alimenticia
        }
    
    def salvar(self):
        """Salva o colaborador no arquivo JSON"""
        arquivo = 'data/colaboradores.json'
        
        # Criar diretório se não existir
        os.makedirs('data', exist_ok=True)
        
        # Carregar colaboradores existentes
        colaboradores = self.carregar_todos_dados()
        
        # Verificar se é atualização ou novo cadastro
        colaborador_existente = False
        for i, colab_data in enumerate(colaboradores):
            if colab_data.get('codigo') == self.codigo:
                colaboradores[i] = self.to_dict()
                colaborador_existente = True
                break
        
        # Se não existe, adicionar novo
        if not colaborador_existente:
            colaboradores.append(self.to_dict())
        
        # Salvar no arquivo
        try:
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(colaboradores, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Erro ao salvar colaborador: {e}")
            return False
    
    @classmethod
    def from_dict(cls, data):
        """Cria um colaborador a partir de um dicionário"""
        colaborador = cls()
        colaborador.codigo = data.get('codigo', '')
        colaborador.matricula = data.get('matricula', '')
        colaborador.nome = data.get('nome', '')
        colaborador.cpf = data.get('cpf', '')
        colaborador.rg = data.get('rg', '')
        colaborador.orgao_expedidor = data.get('orgao_expedidor', '')
        colaborador.nascimento = data.get('nascimento', '')
        colaborador.sexo = data.get('sexo', '')
        colaborador.estado_civil = data.get('estado_civil', '')
        colaborador.nacionalidade = data.get('nacionalidade', 'Brasileira')
        colaborador.profissao = data.get('profissao', '')
        colaborador.telefone = data.get('telefone', '')
        colaborador.email = data.get('email', '')
        colaborador.cep = data.get('cep', '')
        colaborador.endereco = data.get('endereco', '')
        colaborador.numero = data.get('numero', '')
        colaborador.complemento = data.get('complemento', '')
        colaborador.bairro = data.get('bairro', '')
        colaborador.cidade = data.get('cidade', '')
        colaborador.estado = data.get('estado', '')
        colaborador.cargo = data.get('cargo', '')
        colaborador.funcao = (data.get('funcao', '') or '').upper()
        colaborador.setor = data.get('setor', '')
        colaborador.departamento = data.get('departamento', '')
        colaborador.salario = data.get('salario', '')
        colaborador.data_admissao = data.get('data_admissao', '')
        colaborador.data_rescisao = data.get('data_rescisao', '')
        colaborador.nit = data.get('nit', '')
        colaborador.ativo = data.get('ativo', True)
        colaborador.login = data.get('login', '')
        colaborador.senha = data.get('senha', '123456')
        colaborador.nivel_acesso = data.get('nivel_acesso', colaborador.definir_nivel_acesso())
        colaborador.data_cadastro = data.get('data_cadastro', '')
        
        # Adicionar campos RH
        colaborador.dependentes = data.get('dependentes', 0)
        colaborador.salario_familia = data.get('salario_familia', False)
        colaborador.salario_familia_valor = data.get('salario_familia_valor', 0.0)
        colaborador.vt_passagens = data.get('vt_passagens', 0)
        colaborador.vt_valor = data.get('vt_valor', 0.0)
        colaborador.va = data.get('va', False)  # Boolean correto
        colaborador.va_valor = data.get('va_valor', 0.0)
        colaborador.insalubridade = data.get('insalubridade', 0.0)
        colaborador.periculosidade = data.get('periculosidade', 0.0)
        colaborador.pensao_alimenticia = data.get('pensao_alimenticia', 0.0)
        
        return colaborador
    
    @classmethod
    def carregar_todos(cls):
        """Carrega todos os colaboradores do arquivo JSON"""
        arquivo = 'data/colaboradores.json'
        if not os.path.exists(arquivo):
            return []
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                dados = json.load(f)
                return dados  # Retorna os dados brutos para compatibilidade
        except:
            return []
    
    @staticmethod
    def autenticar(login, senha):
        """Autentica um colaborador pelo login e senha"""
        colaboradores = Colaborador.carregar_todos()
        for colab_data in colaboradores:
            if (colab_data.get('login', '') == login and 
                colab_data.get('senha', '') == senha and 
                colab_data.get('ativo', True)):
                return Colaborador.from_dict(colab_data)
        return None
    
    @staticmethod
    def buscar_por_login(login):
        """Busca colaborador pelo login"""
        colaboradores = Colaborador.carregar_todos()
        for colab_data in colaboradores:
            if colab_data.get('login', '') == login:
                return Colaborador.from_dict(colab_data)
        return None
    
    @staticmethod
    def buscar_por_codigo(codigo):
        """Busca colaborador pelo código"""
        colaboradores = Colaborador.carregar_todos()
        for colab_data in colaboradores:
            if colab_data.get('codigo', '') == codigo:
                return Colaborador.from_dict(colab_data)
        return None
    
    @staticmethod
    def buscar_por_nome(nome):
        """Busca colaboradores pelo nome (busca parcial)"""
        colaboradores = Colaborador.carregar_todos()
        resultados = []
        
        for colab_data in colaboradores:
            if nome.lower() in colab_data.get('nome', '').lower():
                resultados.append(Colaborador.from_dict(colab_data))
        
        return resultados
    
    @staticmethod
    def excluir(codigo):
        """Exclui um colaborador pelo código"""
        arquivo = 'data/colaboradores.json'
        colaboradores = Colaborador.carregar_todos()
        
        colaboradores_filtrados = [c for c in colaboradores if c.get('codigo') != codigo]
        
        if len(colaboradores_filtrados) < len(colaboradores):
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(colaboradores_filtrados, f, ensure_ascii=False, indent=2)
            return True
        
        return False
    
    @staticmethod
    def contar_total():
        """Conta o total de colaboradores cadastrados"""
        return len(Colaborador.carregar_todos())
    
    @staticmethod
    def contar_ativos():
        """Conta o total de colaboradores ativos"""
        colaboradores = Colaborador.carregar_todos()
        return len([c for c in colaboradores if c.get('ativo', True)])
    
    @staticmethod
    def listar_por_setor():
        """Lista colaboradores agrupados por setor"""
        colaboradores = Colaborador.carregar_todos()
        setores = {}
        
        for colab_data in colaboradores:
            setor = colab_data.get('setor', 'Não informado')
            if setor not in setores:
                setores[setor] = []
            setores[setor].append(colab_data)
        
        return setores

    @staticmethod
    def criar_pasta_colaborador(nome_colaborador: str) -> str:
        """Cria pasta do colaborador se não existir e retorna o caminho"""
        pasta_base = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Mestres e Diretores"
        pasta_colaborador = os.path.join(pasta_base, nome_colaborador)
        
        try:
            os.makedirs(pasta_colaborador, exist_ok=True)
            return pasta_colaborador
        except Exception as e:
            print(f"Erro ao criar pasta do colaborador: {e}")
            return pasta_base