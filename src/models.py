from dataclasses import dataclass, fields
from datetime import date
from .errors import InvalidValidationError

today = date.today().year

@dataclass()
class Detail:
	id: str
	name: str
	category: str
	year: int
	material: str
	inUseDays: int
	def __post_init__(self):
		for field in fields(self):
			value = getattr(self, field.name)
			# Проверка на расхождение типов данных
			if not isinstance(value, field.type):
				raise InvalidValidationError(f'Поле {field.name} не соответствует своему типу {field.type}')
			# Проверка на пустые строковые поля
			if isinstance(value, str) and not value.strip():
				raise InvalidValidationError('В объект переданы пустые поля:', field.name)
		# Проверка на корректность введенного года
		if (self.year > today):
			raise InvalidValidationError('Передан будущий год:', self.year)
		# Проверка на корректность срока эксплуатации
		if (self.inUseDays < 0):
			raise InvalidValidationError('Срок эксплуатации детали не может быть отрицательным')
		if ((today-self.year+1)*365 < self.inUseDays):
			raise InvalidValidationError('Указан слишком большой срок эксплуатации детали')

