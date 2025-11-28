import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class Turma:
    def __init__(self, id_turma: str = "", contrato: str = "", nome: str = "", 
                 mestre: str = "", max_alunos: int = 30, tempo_aula: str = "01:30",
                 horario_inicio: str = "08:00", horario_termino: str = "09:30",
                 alunos: List[str] = None, data_criacao: str = ""):
        self.id_turma = id_turma
        self.contrato = contrato
        self.nome = nome
        self.mestre = mestre
        self.max_alunos = max_alunos
        self.tempo_aula = tempo_aula
        self.horario_inicio = horario_inicio
        self.horario_termino = horario_termino
        self.alunos = alunos or []
        self.data_criacao = data_criacao or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    @staticmethod
    def get_siglas_contratos():
        """Retorna as siglas dos contratos disponíveis"""
        return {
            'Azul': 'AZ',
            'Amarelo': 'AM', 
            'Verde': 'VD',
            'Vermelho': 'VM',
            'Violeta': 'VI',
            'Cinza': 'CI',
            'Preto': 'PR',
            'Branco': 'BR'
        }
    
    @staticmethod
    def gerar_id_turma(contrato: str) -> str:
        """Gera ID automático da turma baseado na sigla do contrato + ano + número sequencial"""
        siglas = Turma.get_siglas_contratos()
        sigla = siglas.get(contrato, 'XX')
        ano = datetime.now().year
        
        # Buscar turmas existentes com mesma sigla e ano
        turmas_existentes = Turma.carregar_todas()
        contador = 1
        
        for turma in turmas_existentes:
            if turma.get('id_turma', '').startswith(f"{sigla}{ano}"):
                try:
                    numero = int(turma.get('id_turma', '')[-1])
                    if numero >= contador:
                        contador = numero + 1
                except ValueError:
                    continue
        
        return f"{sigla}{ano}{contador}"
    
    @staticmethod
    def calcular_horario_termino(horario_inicio: str, tempo_aula: str) -> str:
        """Calcula horário de término baseado no início e tempo de aula"""
        try:
            # Converter horário de início
            hora_inicio, min_inicio = map(int, horario_inicio.split(':'))
            inicio = datetime.now().replace(hour=hora_inicio, minute=min_inicio, second=0, microsecond=0)
            
            # Converter tempo de aula
            hora_aula, min_aula = map(int, tempo_aula.split(':'))
            duracao = timedelta(hours=hora_aula, minutes=min_aula)
            
            # Calcular término
            termino = inicio + duracao
            return termino.strftime("%H:%M")
        except:
            return "09:30"  # Valor padrão em caso de erro
    
    def to_dict(self) -> Dict:
        """Converte a turma para dicionário"""
        return {
            'id_turma': self.id_turma,
            'contrato': self.contrato,
            'nome': self.nome,
            'mestre': self.mestre,
            'max_alunos': self.max_alunos,
            'tempo_aula': self.tempo_aula,
            'horario_inicio': self.horario_inicio,
            'horario_termino': self.horario_termino,
            'alunos': self.alunos,
            'data_criacao': self.data_criacao
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'Turma':
        """Cria uma turma a partir de um dicionário"""
        return Turma(
            id_turma=data.get('id_turma', ''),
            contrato=data.get('contrato', ''),
            nome=data.get('nome', ''),
            mestre=data.get('mestre', ''),
            max_alunos=data.get('max_alunos', 30),
            tempo_aula=data.get('tempo_aula', '01:30'),
            horario_inicio=data.get('horario_inicio', '08:00'),
            horario_termino=data.get('horario_termino', '09:30'),
            alunos=data.get('alunos', []),
            data_criacao=data.get('data_criacao', '')
        )
    
    @staticmethod
    def get_arquivo_dados() -> str:
        """Retorna o caminho do arquivo de dados das turmas"""
        # Obter o diretório do arquivo atual (models)
        dir_atual = os.path.dirname(os.path.abspath(__file__))
        # Subir um nível para chegar ao diretório raiz do projeto
        dir_projeto = os.path.dirname(dir_atual)
        # Construir o caminho para o arquivo de dados
        return os.path.join(dir_projeto, 'data', 'turmas.json')
    
    @staticmethod
    def carregar_todas() -> List[Dict]:
        """Carrega todas as turmas do arquivo JSON"""
        arquivo = Turma.get_arquivo_dados()
        if not os.path.exists(arquivo):
            return []
        
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    @staticmethod
    def salvar_todas(turmas: List[Dict]) -> bool:
        """Salva todas as turmas no arquivo JSON"""
        try:
            # Criar diretório se não existir
            os.makedirs('data', exist_ok=True)
            
            arquivo = Turma.get_arquivo_dados()
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(turmas, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"Erro ao salvar turmas: {e}")
            return False
    
    def salvar(self) -> bool:
        """Salva a turma atual"""
        turmas = Turma.carregar_todas()
        
        # Verificar se é uma atualização ou nova turma
        turma_existente = False
        for i, turma in enumerate(turmas):
            if turma.get('id_turma') == self.id_turma:
                turmas[i] = self.to_dict()
                turma_existente = True
                break
        
        if not turma_existente:
            turmas.append(self.to_dict())
        
        return Turma.salvar_todas(turmas)
    
    @staticmethod
    def buscar_por_id(id_turma: str) -> Optional['Turma']:
        """Busca uma turma pelo ID"""
        turmas = Turma.carregar_todas()
        for turma_data in turmas:
            if turma_data.get('id_turma') == id_turma:
                return Turma.from_dict(turma_data)
        return None
    
    @staticmethod
    def excluir(id_turma: str) -> bool:
        """Exclui uma turma pelo ID"""
        turmas = Turma.carregar_todas()
        turmas_filtradas = [t for t in turmas if t.get('id_turma') != id_turma]
        
        if len(turmas_filtradas) < len(turmas):
            return Turma.salvar_todas(turmas_filtradas)
        return False
    
    def adicionar_aluno(self, matricula_aluno: str) -> bool:
        """Adiciona um aluno à turma"""
        if len(self.alunos) >= self.max_alunos:
            return False
        
        if matricula_aluno not in self.alunos:
            self.alunos.append(matricula_aluno)
            return self.salvar()
        return False
    
    def remover_aluno(self, matricula_aluno: str) -> bool:
        """Remove um aluno da turma"""
        if matricula_aluno in self.alunos:
            self.alunos.remove(matricula_aluno)
            return self.salvar()
        return False
    
    @staticmethod
    def criar_pasta_turma(nome_turma: str) -> str:
        """Cria pasta da turma se não existir e retorna o caminho"""
        pasta_base = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Turmas"
        pasta_turma = os.path.join(pasta_base, nome_turma)
        
        try:
            os.makedirs(pasta_turma, exist_ok=True)
            return pasta_turma
        except Exception as e:
            print(f"Erro ao criar pasta da turma: {e}")
            return pasta_base