from src.catalog import Catalog
from src.models import Detail
from src.errors import InvalidValidationError, DuplicateIdError, NotFoundError


def main():
	cat = Catalog()
	det1 = Detail("item-1", "Лопатка турбины", "Двигатель", 2023, "Титан", 150)
	det2 = Detail("item-2", "Винт", "Шасси", 2020, "Сталь", 10)
	det3 = Detail("item-3", "Шестерня", "Двигатель", 2022, "Сталь", 100)
	cat.add(det1)
	cat.add(det2)
	cat.add(det3)

	print("Детали в каталоге:")
	for det in cat:
		print(det)

	print("\nПоиск по категории 'Двигатель':", cat.find_by_category("Двигатель"))
	print("Поиск по названию 'винт':", cat.find_by_name("винт"))

	try:
		Detail("item-4", "", "Шасси", 2020, "Сталь", 10)
	except InvalidValidationError as error:
		print("\nОшибка валидации:", error)

	try:
		cat.add(det1)
	except DuplicateIdError as error:
		print("Ошибка добавления:", error)

	try:
		cat.get("missing")
	except NotFoundError as error:
		print("Ошибка поиска:", error)

	print("После ошибок программа продолжает работу. Деталей в каталоге:", len(cat))

	cat.save_to_json("data.json")
	print("\nКаталог сохранён в data.json")

	loaded_cat = Catalog()
	loaded_cat.load_from_json("data.json")
	print("Детали, загруженные из файла:")
	for det in loaded_cat:
		print(det)

	readonly = loaded_cat.as_readonly()
	print("\nКаталог только для чтения:", list(readonly))
	print("Найдена деталь:", readonly.get("item-1"))
	try:
		readonly.remove("item-1")
	except PermissionError as error:
		print("Ошибка изменения каталога:", error)
	print("После попытки удаления деталей в каталоге:", len(readonly))


if __name__ == "__main__":
	main()
