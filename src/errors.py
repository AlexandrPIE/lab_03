# Общая ошибка класса
class CatalogError(Exception):
	pass

# Ошибка валидации объекта
class InvalidValidationError(CatalogError):
	pass

# Ошибка дублирования ID
class DuplicateIdError(CatalogError):
	pass

# Не найден объект
class NotFoundError(CatalogError):
	pass

# Неподдерживаемая версия формата данных
class UnsupportedVersionFormat(CatalogError):
	pass

# Файл JSON сломан или не содержит нужных полей
class BitenFileError(CatalogError):
	pass

# Ошибка отмены последнего действия
class NothingToUndo(CatalogError):
	pass

