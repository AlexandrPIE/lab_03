from .models import Detail
from .errors import DuplicateIdError, NotFoundError, BitenFileError, UnsupportedVersionFormat, NothingToUndo
from dataclasses import asdict
from copy import copy
import json


class ReadOnlyCatalog:
	def __init__(self, catalog: 'Catalog'):
		self._catalog = catalog
	def get(self, itemId):
		return copy(self._catalog.get(itemId))
	def find_by_category(self, category):
		return [copy(item) for item in self._catalog.find_by_category(category)]
	def find_by_name(self, name):
		return [copy(item) for item in self._catalog.find_by_name(name)]
	def __len__(self):
		return len(self._catalog)
	def __contains__(self, itemId):
		return itemId in self._catalog
	def __iter__(self):
		return iter([copy(item) for item in self._catalog])
	# Запрет
	def add(self, item):
		raise PermissionError('Каталог в этом режиме нельзя изменять')
	def remove(self, itemId):
		raise PermissionError('Каталог в этом режиме нельзя изменять')
	def load_from_json(self, filepath):
		raise PermissionError('Каталог в этом режиме нельзя изменять')
	def undo(self):
		raise PermissionError('Каталог в этом режиме нельзя изменять')


class Catalog:
	def __init__(self):
		self._items = {}
		self._indexed_category = {}
		self._history = []
	def add(self, item):
		if (item.id in self._items):
			raise DuplicateIdError('Эта деталь уже есть в каталоге')
		else:
			self._items[item.id] = item
			if item.category in self._indexed_category:
				self._indexed_category[item.category].add(item.id) 
			else: self._indexed_category[item.category] = set([item.id])
			self._history.append(('add', item))
				
	def get(self, itemId):
		if (not itemId in self._items):
			raise NotFoundError('Такой детали нет в каталоге')
		else:
			return self._items[itemId]
	def remove(self, itemId):
		if (not itemId in self._items):
			raise NotFoundError('Такой детали нет в каталоге')
		else:
			p = self._items.pop(itemId)
			self._indexed_category[p.category].remove(itemId)
			self._history.append(('remove', p))
	def undo(self):
		if self._history == []: raise NothingToUndo('Отсутствуют действия для отмены')
		le = self._history.pop()
		match (le[0]):
			case 'add':
				self._items.pop(le[1].id)
				self._indexed_category[le[1].category].remove(le[1].id)
			case 'remove':
				self._items[le[1].id] = le[1]
				if le[1].category in self._indexed_category:
					self._indexed_category[le[1].category].add(le[1].id)
				else: self._indexed_category[le[1].category] = set([le[1].id])
			case 'load':
				self._items = le[1]
				self._rebuild_index(self._items.values())
	def find_by_category(self, category):
		ids = self._indexed_category.get(category, set())
		return [self._items[id] for id in ids]
	def find_by_name(self, name):
		x = [d for d in self._items.values() if name.lower() in d.name.lower()]
		return x
	def __len__(self):
		return len(self._items)
	def __contains__(self, id):
		return id in self._items
	def __iter__(self):
		return iter(sorted(self._items.values(), key=lambda x:x.id))
	def save_to_json(self, filepath):
		l = {"format_version": 1, "items": [asdict(item) for item in self._items.values()]}
		with open(filepath, mode='w', encoding='utf-8') as f:
			json.dump(l, f, ensure_ascii=False, indent=2)
	def _rebuild_index(self, items):
		self._indexed_category = {}
		for item in items:
			if item.category in self._indexed_category:
				self._indexed_category[item.category].add(item.id) 
			else: self._indexed_category[item.category] = set([item.id])
	def load_from_json(self, filepath):
		try:
			with open(filepath, mode='r', encoding='utf-8') as f:
				data = json.load(f)
		except Exception: raise BitenFileError(f'Файл поврежден {Exception}')
		if not isinstance(data, dict):
			raise BitenFileError('Некорректная структура JSON')
		if ('format_version' not in data or data['format_version'] != 1): 
			raise UnsupportedVersionFormat('Неподдерживаемая версия формата или ее отсутствие')
		if 'items' not in data or not isinstance(data['items'], list): raise BitenFileError('В файле отсутствует список items')
		new_items = {}
		for i in data['items']:
			try:
				det = Detail(**i)
			except Exception: raise BitenFileError('Ошибка при создании детали из JSON')
			if det.id in new_items:
				raise DuplicateIdError(f'ID детали {det.id} уже есть в файле')
			new_items[det.id] = det
		
		self._history.append(('load', self._items))
		self._items = new_items
		self._rebuild_index(new_items.values())
	def as_readonly(self):
		return ReadOnlyCatalog(self)

