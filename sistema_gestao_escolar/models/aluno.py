import json
import os
from datetime import datetime

class Aluno:
    def __init__(self, id=None):
        self.id = id or self.gerar_id()
        # Dados pessoais
        self.nome = ""
        self.cpf = ""
        self.rg = ""
        self.orgao_expedidor = ""
        self.aura = ""
        self.titulo = ""
        self.nascimento = ""
        self.idade = ""  # Adicionar este atributo
        self.sexo = ""
        self.estado_civil = ""
        self.telefone = ""
        self.email = ""
        self.cep = ""
        self.endereco = ""
        self.numero = ""
        self.complemento = ""
        self.bairro = ""
        self.cidade = ""
        self.estado = ""
        
        # Nacionalidade
        self.nacionalidade = ""
        
        # Status do aluno
        self.status = "Ativo"  # Adicionar este atributo
        
        # Dados contratuais
        self.matricula = ""
        self.data_matricula = ""
        self.curso = ""
        self.serie = ""
        self.turma = ""
        self.turno = ""
        self.mensalidade = ""
        self.desconto = ""
        self.desconto_valor = ""  # Novo campo para desconto em valor
        self.valor_final = ""
        self.dia_vencimento = ""
        self.status_contrato = "Ativo"
        self.observacoes_contrato = ""
        
        # Dados do boletim
        self.media_geral = ""
        self.faltas_total = ""
        self.situacao = "Cursando"
        self.observacoes_boletim = ""
        self.notas = {}  # Dicionário para armazenar notas por mês e disciplina
        
    def gerar_id(self):
        # Gera um ID único baseado no timestamp
        return int(datetime.now().timestamp() * 1000)
        
    def calcular_idade(self):
        if self.nascimento:
            try:
                nascimento = datetime.strptime(self.nascimento, '%d/%m/%Y')
                hoje = datetime.now()
                idade = hoje.year - nascimento.year
                if hoje.month < nascimento.month or (hoje.month == nascimento.month and hoje.day < nascimento.day):
                    idade -= 1
                self.idade = str(idade)  # Definir o atributo
                return idade
            except:
                self.idade = ""
                return None
        self.idade = ""
        return None
        
    def validar_cpf(self):
        # Remove caracteres não numéricos
        cpf = ''.join(filter(str.isdigit, self.cpf))
        
        # Verifica se tem 11 dígitos
        if len(cpf) != 11:
            return False
            
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
            
        # Validação do primeiro dígito verificador
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        if int(cpf[9]) != digito1:
            return False
            
        # Validação do segundo dígito verificador
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        return int(cpf[10]) == digito2
        
    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'cpf': self.cpf,
            'rg': self.rg,
            'orgao_expedidor': self.orgao_expedidor,
            'aura': self.aura,
            'titulo': self.titulo,
            'nascimento': self.nascimento,
            'idade': self.idade,  # Adicionar esta linha
            'sexo': self.sexo,
            'estado_civil': self.estado_civil,
            'telefone': self.telefone,
            'email': self.email,
            'cep': self.cep,
            'endereco': self.endereco,
            'numero': self.numero,
            'complemento': self.complemento,
            'bairro': self.bairro,
            'cidade': self.cidade,
            'estado': self.estado,
            'nacionalidade': self.nacionalidade,
            'status': self.status,  # Adicionar esta linha
            'matricula': self.matricula,
            'data_matricula': self.data_matricula,
            'curso': self.curso,
            'serie': self.serie,
            'turma': self.turma,
            'turno': self.turno,
            'mensalidade': self.mensalidade,
            'desconto': self.desconto,
            'valor_final': self.valor_final,
            'dia_vencimento': self.dia_vencimento,
            'status_contrato': self.status_contrato,
            'observacoes_contrato': self.observacoes_contrato,
            'media_geral': self.media_geral,
            'faltas_total': self.faltas_total,
            'situacao': self.situacao,
            'observacoes_boletim': self.observacoes_boletim,
            'notas': self.notas
        }
        
    @classmethod
    def from_dict(cls, data):
        """Cria um aluno a partir de um dicionário"""
        if not isinstance(data, dict):
            raise TypeError(f"Esperado dicionário, recebido {type(data)}")
            
        aluno = cls(data.get('id'))
        
        # Dados pessoais
        aluno.nome = data.get('nome', '')
        aluno.cpf = data.get('cpf', '')
        aluno.rg = data.get('rg', '')
        aluno.orgao_expedidor = data.get('orgao_expedidor', '')
        aluno.aura = data.get('aura', '')
        aluno.titulo = data.get('titulo', '')
        aluno.nascimento = data.get('nascimento', '')
        aluno.idade = data.get('idade', '')  # Adicionar esta linha
        aluno.sexo = data.get('sexo', '')
        aluno.estado_civil = data.get('estado_civil', '')
        aluno.telefone = data.get('telefone', '')
        aluno.email = data.get('email', '')
        aluno.cep = data.get('cep', '')
        aluno.endereco = data.get('endereco', '')
        aluno.numero = data.get('numero', '')
        aluno.complemento = data.get('complemento', '')
        aluno.bairro = data.get('bairro', '')
        aluno.cidade = data.get('cidade', '')
        aluno.estado = data.get('estado', '')
        
        # Nacionalidade
        aluno.nacionalidade = data.get('nacionalidade', '')
        
        # Status do aluno
        aluno.status = data.get('status', 'Ativo')
        
        # Dados contratuais
        aluno.matricula = data.get('matricula', '')
        aluno.data_matricula = data.get('data_matricula', '')
        aluno.curso = data.get('curso', '')
        aluno.serie = data.get('serie', '')
        aluno.turma = data.get('turma', '')
        aluno.turno = data.get('turno', '')
        aluno.mensalidade = data.get('mensalidade', '')
        aluno.desconto = data.get('desconto', '')
        aluno.valor_final = data.get('valor_final', '')
        aluno.dia_vencimento = data.get('dia_vencimento', '')
        aluno.status_contrato = data.get('status_contrato', 'Ativo')
        aluno.observacoes_contrato = data.get('observacoes_contrato', '')
        
        # Dados do boletim
        aluno.media_geral = data.get('media_geral', '')
        aluno.faltas_total = data.get('faltas_total', '')
        aluno.situacao = data.get('situacao', 'Cursando')
        aluno.observacoes_boletim = data.get('observacoes_boletim', '')
        
        # Tratar notas de forma segura
        notas_data = data.get('notas', {})
        if isinstance(notas_data, dict):
            aluno.notas = notas_data
        else:
            aluno.notas = {}
            
        return aluno
        
    def salvar(self):
        """Salva o aluno no arquivo JSON"""
        # Usar caminho absoluto baseado no diretório do script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        arquivo = os.path.join(base_dir, 'data', 'alunos.json')
        
        # Criar diretório se não existir
        os.makedirs(os.path.dirname(arquivo), exist_ok=True)
        
        # Carregar alunos existentes
        alunos = []
        if os.path.exists(arquivo):
            try:
                with open(arquivo, 'r', encoding='utf-8') as f:
                    dados = json.load(f)
                    alunos = dados
            except:
                alunos = []
        
        # Verificar se é atualização ou novo aluno
        aluno_existente = False
        for i, aluno_data in enumerate(alunos):
            if aluno_data.get('id') == self.id:
                alunos[i] = self.to_dict()
                aluno_existente = True
                break
        
        if not aluno_existente:
            alunos.append(self.to_dict())
        
        # Salvar no arquivo
        try:
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(alunos, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Erro ao salvar aluno: {e}")
            return False
    
    @classmethod
    def carregar_todos(cls):
        """Carrega todos os alunos do arquivo JSON"""
        # Usar caminho absoluto baseado no diretório do script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        arquivo = os.path.join(base_dir, 'data', 'alunos.json')
        
        if not os.path.exists(arquivo):
            return []
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                dados = json.load(f)
                print(f"Tipo dos dados carregados: {type(dados)}")
                print(f"Número de itens: {len(dados) if isinstance(dados, list) else 'N/A'}")
                
                # Verificar se dados é uma lista
                if not isinstance(dados, list):
                    print(f"ERRO: Dados não são uma lista, são: {type(dados)}")
                    return []
                
                alunos = []
                for i, aluno_data in enumerate(dados):
                    print(f"Processando item {i}: tipo = {type(aluno_data)}")
                    if not isinstance(aluno_data, dict):
                        print(f"ERRO: Item {i} não é um dicionário, é: {type(aluno_data)}")
                        continue
                    
                    try:
                        aluno = cls.from_dict(aluno_data)
                        alunos.append(aluno)
                    except Exception as e:
                        print(f"Erro ao criar aluno do item {i}: {e}")
                        continue
                
                return alunos
        except Exception as e:
            print(f"Erro ao carregar alunos: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    @classmethod
    def buscar_por_id(cls, id):
        """Busca um aluno pelo ID"""
        alunos = cls.carregar_todos()
        for aluno in alunos:
            if aluno.id == id:
                return aluno
        return None
    
    @classmethod
    def buscar_por_matricula(cls, matricula):
        """Busca um aluno pela matrícula"""
        alunos = cls.carregar_todos()
        for aluno in alunos:
            if aluno.matricula == matricula:
                return aluno
        return None
    
    def excluir(self):
        """Exclui o aluno do arquivo JSON"""
        # Usar caminho absoluto baseado no diretório do script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        arquivo = os.path.join(base_dir, 'data', 'alunos.json')
        
        if not os.path.exists(arquivo):
            return False
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                dados = json.load(f)
            
            # Filtrar o aluno a ser excluído
            alunos_filtrados = [aluno for aluno in dados if aluno.get('id') != self.id]
            
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(alunos_filtrados, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"Erro ao excluir aluno: {e}")
            return False
    
    @staticmethod
    def contar_total():
        """Conta o total de alunos cadastrados"""
        # Obter o diretório do script atual
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Subir um nível para chegar ao diretório raiz do projeto
        project_dir = os.path.dirname(script_dir)
        arquivo = os.path.join(project_dir, 'data', 'alunos.json')
        
        if not os.path.exists(arquivo):
            return 0
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                alunos = json.load(f)
                return len(alunos)
        except Exception as e:
            print(f"Erro ao contar alunos: {e}")
            return 0
    
    @staticmethod
    def contar_ativos():
        """Conta o total de alunos ativos"""
        # Obter o diretório do script atual
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Subir um nível para chegar ao diretório raiz do projeto
        project_dir = os.path.dirname(script_dir)
        arquivo = os.path.join(project_dir, 'data', 'alunos.json')
        
        if not os.path.exists(arquivo):
            return 0
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                alunos = json.load(f)
                return len([a for a in alunos if a.get('status', 'Ativo') == 'Ativo'])
        except Exception as e:
            print(f"Erro ao contar alunos ativos: {e}")
            return 0
    
    def __str__(self):
        return f"Aluno: {self.nome} - CPF: {self.cpf}"
    
    @staticmethod
    def criar_pasta_aluno(nome_aluno: str) -> str:
        """Cria pasta do aluno se não existir e retorna o caminho"""
        pasta_base = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Alunos"
        pasta_aluno = os.path.join(pasta_base, nome_aluno)
        
        try:
            os.makedirs(pasta_aluno, exist_ok=True)
            return pasta_aluno
        except Exception as e:
            print(f"Erro ao criar pasta do aluno: {e}")
            return pasta_base
