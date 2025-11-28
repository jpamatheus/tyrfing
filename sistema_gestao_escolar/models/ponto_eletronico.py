from datetime import datetime, date, time
from decimal import Decimal
import json
import os

class RegistroPonto:
    def __init__(self, colaborador_id, data, entrada=None, saida_intervalo=None, 
                 retorno_intervalo=None, saida=None):
        self.colaborador_id = colaborador_id
        self.data = data if isinstance(data, date) else datetime.strptime(data, '%Y-%m-%d').date()
        self.entrada = entrada
        self.saida_intervalo = saida_intervalo
        self.retorno_intervalo = retorno_intervalo
        self.saida = saida
        self.observacoes = ""
        
    def to_dict(self):
        return {
            'colaborador_id': self.colaborador_id,
            'data': self.data.strftime('%Y-%m-%d'),
            'entrada': self.entrada.strftime('%H:%M') if self.entrada else None,
            'saida_intervalo': self.saida_intervalo.strftime('%H:%M') if self.saida_intervalo else None,
            'retorno_intervalo': self.retorno_intervalo.strftime('%H:%M') if self.retorno_intervalo else None,
            'saida': self.saida.strftime('%H:%M') if self.saida else None,
            'observacoes': self.observacoes
        }
    
    @classmethod
    def from_dict(cls, data):
        registro = cls(
            colaborador_id=data['colaborador_id'],
            data=data['data']
        )
        
        if data.get('entrada'):
            registro.entrada = datetime.strptime(data['entrada'], '%H:%M').time()
        if data.get('saida_intervalo'):
            registro.saida_intervalo = datetime.strptime(data['saida_intervalo'], '%H:%M').time()
        if data.get('retorno_intervalo'):
            registro.retorno_intervalo = datetime.strptime(data['retorno_intervalo'], '%H:%M').time()
        if data.get('saida'):
            registro.saida = datetime.strptime(data['saida'], '%H:%M').time()
        
        registro.observacoes = data.get('observacoes', '')
        return registro
    
    def calcular_horas_trabalhadas(self):
        """Calcula as horas trabalhadas no dia"""
        if not self.entrada or not self.saida:
            return Decimal('0')
        
        # Converter para datetime para facilitar cálculos
        entrada_dt = datetime.combine(self.data, self.entrada)
        saida_dt = datetime.combine(self.data, self.saida)
        
        # Calcular tempo total
        tempo_total = saida_dt - entrada_dt
        horas_total = Decimal(str(tempo_total.total_seconds() / 3600))
        
        # Subtrair intervalo se houver
        if self.saida_intervalo and self.retorno_intervalo:
            saida_intervalo_dt = datetime.combine(self.data, self.saida_intervalo)
            retorno_intervalo_dt = datetime.combine(self.data, self.retorno_intervalo)
            
            tempo_intervalo = retorno_intervalo_dt - saida_intervalo_dt
            horas_intervalo = Decimal(str(tempo_intervalo.total_seconds() / 3600))
            
            horas_total -= horas_intervalo
        
        return horas_total.quantize(Decimal('0.01'))
    
    def calcular_horas_extras(self, carga_horaria_diaria=Decimal('8')):
        """Calcula horas extras baseado na carga horária diária"""
        horas_trabalhadas = self.calcular_horas_trabalhadas()
        
        if horas_trabalhadas > carga_horaria_diaria:
            return (horas_trabalhadas - carga_horaria_diaria).quantize(Decimal('0.01'))
        
        return Decimal('0')
    
    def esta_completo(self):
        """Verifica se o registro do dia está completo"""
        return all([self.entrada, self.saida])

class PontoEletronico:
    def __init__(self):
        self.arquivo_dados = 'data/ponto_eletronico.json'
        self.registros = self.carregar_registros()
    
    def carregar_registros(self):
        """Carrega registros do arquivo JSON"""
        if not os.path.exists(self.arquivo_dados):
            return []
        
        try:
            with open(self.arquivo_dados, 'r', encoding='utf-8') as f:
                dados = json.load(f)
                return [RegistroPonto.from_dict(reg) for reg in dados]
        except Exception as e:
            print(f"Erro ao carregar registros de ponto: {e}")
            return []
    
    def salvar_registros(self):
        """Salva registros no arquivo JSON"""
        try:
            # Criar diretório se não existir
            os.makedirs(os.path.dirname(self.arquivo_dados), exist_ok=True)
            
            dados = [reg.to_dict() for reg in self.registros]
            with open(self.arquivo_dados, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Erro ao salvar registros de ponto: {e}")
            return False
    
    def obter_registro_dia(self, colaborador_id, data):
        """Obtém o registro de ponto de um colaborador em uma data específica"""
        if isinstance(data, str):
            data = datetime.strptime(data, '%Y-%m-%d').date()
        
        for registro in self.registros:
            if registro.colaborador_id == colaborador_id and registro.data == data:
                return registro
        
        return None
    
    def registrar_ponto(self, colaborador_id, tipo_registro, horario=None):
        """Registra um ponto (entrada, saída intervalo, retorno intervalo, saída)"""
        if horario is None:
            horario = datetime.now().time()
        elif isinstance(horario, str):
            horario = datetime.strptime(horario, '%H:%M').time()
        
        hoje = date.today()
        registro = self.obter_registro_dia(colaborador_id, hoje)
        
        if registro is None:
            registro = RegistroPonto(colaborador_id, hoje)
            self.registros.append(registro)
        
        # Registrar o ponto baseado no tipo
        if tipo_registro == 'entrada':
            registro.entrada = horario
        elif tipo_registro == 'saida_intervalo':
            registro.saida_intervalo = horario
        elif tipo_registro == 'retorno_intervalo':
            registro.retorno_intervalo = horario
        elif tipo_registro == 'saida':
            registro.saida = horario
        
        return self.salvar_registros()
    
    def obter_registros_periodo(self, colaborador_id, data_inicio, data_fim):
        """Obtém registros de um colaborador em um período"""
        if isinstance(data_inicio, str):
            data_inicio = datetime.strptime(data_inicio, '%Y-%m-%d').date()
        if isinstance(data_fim, str):
            data_fim = datetime.strptime(data_fim, '%Y-%m-%d').date()
        
        registros_periodo = []
        for registro in self.registros:
            if (registro.colaborador_id == colaborador_id and 
                data_inicio <= registro.data <= data_fim):
                registros_periodo.append(registro)
        
        return sorted(registros_periodo, key=lambda x: x.data)
    
    def calcular_horas_mes(self, colaborador_id, ano, mes):
        """Calcula total de horas trabalhadas e extras no mês"""
        from calendar import monthrange
        from datetime import timedelta
        
        data_inicio = date(ano, mes, 1)
        ultimo_dia = monthrange(ano, mes)[1]
        data_fim = date(ano, mes, ultimo_dia)
        
        registros = self.obter_registros_periodo(colaborador_id, data_inicio, data_fim)
        
        total_horas = Decimal('0')
        total_extras_diarios = Decimal('0')
        dias_trabalhados = 0
        
        for registro in registros:
            if registro.esta_completo():
                horas_dia = registro.calcular_horas_trabalhadas()
                extras_dia = registro.calcular_horas_extras()
                
                total_horas += horas_dia
                total_extras_diarios += extras_dia
                dias_trabalhados += 1
        
        # Cálculo de atrasos (horas abaixo da carga diária) e faltas (dias úteis sem registro)
        carga_horaria_diaria = Decimal('8')
        horas_atraso = Decimal('0')
        faltas_dias = 0

        registros_por_data = {reg.data: reg for reg in registros}

        # Contar dias úteis do mês e compor atrasos/faltas por dia
        dias_uteis_mes = 0
        dia_atual = data_inicio
        while dia_atual <= data_fim:
            if dia_atual.weekday() < 5:  # seg-sex
                dias_uteis_mes += 1
                reg = registros_por_data.get(dia_atual)
                if reg and reg.esta_completo():
                    horas_dia = reg.calcular_horas_trabalhadas()
                    if horas_dia < carga_horaria_diaria:
                        horas_atraso += (carga_horaria_diaria - horas_dia)
                else:
                    faltas_dias += 1
            dia_atual = dia_atual + timedelta(days=1)

        # Horas esperadas do mês (dias úteis × 8h)
        horas_esperadas = Decimal(dias_uteis_mes) * carga_horaria_diaria
        saldo_horas = (total_horas - horas_esperadas).quantize(Decimal('0.01'))
        extras_mes = (saldo_horas if saldo_horas > 0 else Decimal('0')).quantize(Decimal('0.01'))
        deficit_mes = ((-saldo_horas) if saldo_horas < 0 else Decimal('0')).quantize(Decimal('0.01'))
        
        return {
            'total_horas': total_horas,
            'total_extras': extras_mes,  # extras do mês (diferença positiva)
            'extras_diarios': total_extras_diarios.quantize(Decimal('0.01')),  # apenas informativo
            'dias_trabalhados': dias_trabalhados,
            'registros': registros,
            'horas_atraso': horas_atraso.quantize(Decimal('0.01')),
            'faltas_dias': faltas_dias,
            'dias_uteis_mes': dias_uteis_mes,
            'horas_esperadas': horas_esperadas.quantize(Decimal('0.01')),
            'saldo_horas': saldo_horas,
            'extras_mes': extras_mes,
            'deficit_mes': deficit_mes
        }
    
    def proximo_registro_esperado(self, colaborador_id):
        """Determina qual é o próximo registro esperado para o colaborador hoje"""
        hoje = date.today()
        registro = self.obter_registro_dia(colaborador_id, hoje)
        
        if registro is None or registro.entrada is None:
            return 'entrada'
        elif registro.saida_intervalo is None:
            return 'saida_intervalo'
        elif registro.retorno_intervalo is None:
            return 'retorno_intervalo'
        elif registro.saida is None:
            return 'saida'
        else:
            return 'completo'