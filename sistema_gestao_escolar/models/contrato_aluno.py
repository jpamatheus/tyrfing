import json
import os
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class ContratoAluno:
    def __init__(self, matricula: str = "", contrato: str = "", mensalidade: float = 0.0, 
                 desconto: float = 0.0, data_primeiro_vencimento: str = "", 
                 data_pagamento_efetivo: str = "", ativo: bool = True, contrato_id: str = None):
        self.contrato_id = contrato_id or str(uuid.uuid4())  # ID único para cada contrato
        self.matricula = matricula
        self.contrato = contrato
        self.mensalidade = mensalidade
        self.desconto = desconto
        self.valor_final = mensalidade - desconto
        self.data_primeiro_vencimento = data_primeiro_vencimento
        self.data_pagamento_efetivo = data_pagamento_efetivo
        self.ativo = ativo
        self.vencimentos = self.gerar_vencimentos()
        self.data_criacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # Dados do boletim associados ao contrato
        self.boletim = {}
    
    def gerar_vencimentos(self) -> List[str]:
        """Gera 11 datas de vencimento baseadas na data do primeiro vencimento"""
        if not self.data_primeiro_vencimento:
            return []
        
        try:
            data_base = datetime.strptime(self.data_primeiro_vencimento, "%d/%m/%Y")
            vencimentos = []
            
            for i in range(11):
                # Adiciona i meses à data base
                if data_base.month + i <= 12:
                    nova_data = data_base.replace(month=data_base.month + i)
                else:
                    anos_adicionais = (data_base.month + i - 1) // 12
                    novo_mes = (data_base.month + i - 1) % 12 + 1
                    nova_data = data_base.replace(year=data_base.year + anos_adicionais, month=novo_mes)
                
                vencimentos.append(nova_data.strftime("%d/%m/%Y"))
            
            return vencimentos
        except ValueError:
            return []
    
    def to_dict(self) -> Dict:
        """Converte o contrato para dicionário"""
        return {
            'contrato_id': self.contrato_id,
            'matricula': self.matricula,
            'contrato': self.contrato,
            'mensalidade': self.mensalidade,
            'desconto': self.desconto,
            'valor_final': self.valor_final,
            'data_primeiro_vencimento': self.data_primeiro_vencimento,
            'data_pagamento_efetivo': self.data_pagamento_efetivo,
            'ativo': self.ativo,
            'vencimentos': self.vencimentos,
            'data_criacao': self.data_criacao,
            'boletim': self.boletim
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'ContratoAluno':
        """Cria um contrato a partir de um dicionário"""
        contrato = ContratoAluno(
            matricula=data.get('matricula', ''),
            contrato=data.get('contrato', ''),
            mensalidade=data.get('mensalidade', 0.0),
            desconto=data.get('desconto', 0.0),
            data_primeiro_vencimento=data.get('data_primeiro_vencimento', ''),
            data_pagamento_efetivo=data.get('data_pagamento_efetivo', ''),
            ativo=data.get('ativo', True),
            contrato_id=data.get('contrato_id')
        )
        
        # Campos adicionais
        contrato.turma = data.get('turma', '')
        contrato.data_criacao = data.get('data_criacao', '')
        contrato.boletim = data.get('boletim', {})
        
        return contrato
    
    @staticmethod
    def carregar_contratos() -> List['ContratoAluno']:
        """Carrega todos os contratos dos alunos"""
        try:
            if os.path.exists('data/contratos_alunos.json'):
                with open('data/contratos_alunos.json', 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return [ContratoAluno.from_dict(item) for item in data]
        except Exception as e:
            print(f"Erro ao carregar contratos: {e}")
        return []
    
    @staticmethod
    def salvar_contratos(contratos: List['ContratoAluno']):
        """Salva todos os contratos dos alunos"""
        try:
            os.makedirs('data', exist_ok=True)
            data = [contrato.to_dict() for contrato in contratos]
            with open('data/contratos_alunos.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar contratos: {e}")
    
    @staticmethod
    def buscar_por_matricula(matricula: str) -> List['ContratoAluno']:
        """Busca todos os contratos de um aluno pela matrícula"""
        contratos = ContratoAluno.carregar_contratos()
        return [c for c in contratos if c.matricula == matricula and c.ativo]
    
    @staticmethod
    def buscar_por_id(contrato_id: str) -> Optional['ContratoAluno']:
        """Busca um contrato específico pelo ID"""
        contratos = ContratoAluno.carregar_contratos()
        for c in contratos:
            if c.contrato_id == contrato_id and c.ativo:
                return c
        return None
    
    @staticmethod
    def adicionar_contrato(contrato: 'ContratoAluno'):
        """Adiciona um novo contrato"""
        contratos = ContratoAluno.carregar_contratos()
        contratos.append(contrato)
        ContratoAluno.salvar_contratos(contratos)
    
    @staticmethod
    def atualizar_contrato(contrato_id: str, contrato_novo: 'ContratoAluno'):
        """Atualiza um contrato existente pelo ID"""
        contratos = ContratoAluno.carregar_contratos()
        for i, c in enumerate(contratos):
            if c.contrato_id == contrato_id:
                contratos[i] = contrato_novo
                break
        ContratoAluno.salvar_contratos(contratos)
    
    @staticmethod
    def excluir_contrato(contrato_id: str):
        """Marca um contrato como inativo pelo ID"""
        contratos = ContratoAluno.carregar_contratos()
        for c in contratos:
            if c.contrato_id == contrato_id:
                c.ativo = False
                break
        ContratoAluno.salvar_contratos(contratos)
    
    @staticmethod
    def salvar_boletim(contrato_id: str, boletim_data: Dict):
        """Salva dados do boletim para um contrato específico"""
        contratos = ContratoAluno.carregar_contratos()
        for c in contratos:
            if c.contrato_id == contrato_id:
                c.boletim = boletim_data
                break
        ContratoAluno.salvar_contratos(contratos)
    
    @staticmethod
    def obter_valor_contrato(nome_contrato: str) -> float:
        """Obtém o valor da mensalidade de um contrato das configurações"""
        try:
            if os.path.exists('data/configuracoes.json'):
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    contratos = config.get('contratos', {})
                    contrato_data = contratos.get(nome_contrato.lower(), {})
                    valor_str = contrato_data.get('valor', '0')
                    # Remove formatação e converte para float
                    valor_str = valor_str.replace('R$', '').replace('.', '').replace(',', '.').strip()
                    return float(valor_str)
        except Exception as e:
            print(f"Erro ao obter valor do contrato: {e}")
        return 0.0
    
    @staticmethod
    def obter_contratos_disponiveis() -> List[str]:
        """Obtém lista de contratos disponíveis das configurações"""
        try:
            if os.path.exists('data/configuracoes.json'):
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    contratos = config.get('contratos', {})
                    return [nome.capitalize() for nome in contratos.keys()]
        except Exception as e:
            print(f"Erro ao obter contratos disponíveis: {e}")
        return ['Azul', 'Verde', 'Amarelo', 'Vermelho', 'Violeta', 'Cinza', 'Preto', 'Branco']
    
    @staticmethod
    def carregar_todos() -> List['ContratoAluno']:
        """Carrega todos os contratos - seguindo o padrão do modelo Aluno"""
        try:
            if os.path.exists('data/contratos.json'):
                with open('data/contratos.json', 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    contratos = []
                    for item in data:
                        # Converter dados do formato atual para o modelo
                        contrato_data = {
                            'contrato_id': item.get('id', str(uuid.uuid4())),
                            'matricula': item.get('matricula', ''),
                            'contrato': item.get('contrato', ''),
                            'mensalidade': ContratoAluno._converter_valor_monetario(item.get('mensalidade', '0')),
                            'desconto': ContratoAluno._converter_valor_monetario(item.get('desconto', '0')),
                            'data_primeiro_vencimento': item.get('primeiro_vencimento', ''),
                            'data_pagamento_efetivo': item.get('data_pagamento_efetivo', ''),
                            'ativo': item.get('ativo', True),
                            'turma': item.get('turma', ''),
                            'data_criacao': item.get('data_criacao', '')
                        }
                        contratos.append(ContratoAluno.from_dict(contrato_data))
                    return contratos
        except Exception as e:
            print(f"Erro ao carregar contratos: {e}")
        return []
    
    @staticmethod
    def _converter_valor_monetario(valor_str: str) -> float:
        """Converte string monetária para float"""
        if not valor_str:
            return 0.0
        try:
            # Remove 'R$', espaços e substitui vírgula por ponto
            valor_limpo = valor_str.replace('R$', '').replace(' ', '').replace(',', '.')
            return float(valor_limpo)
        except (ValueError, AttributeError):
            return 0.0