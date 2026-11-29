class JsonRepository:
    collection = ""  

    def __init__(self, storage):
        self._storage = storage

    def list(self):
        return self._storage.read(self.collection)

    def find(self, predicate):
        return [item for item in self.list() if predicate(item)]

    def find_one(self, predicate):
        return next((item for item in self.list() if predicate(item)), None)

    def get(self, item_id):
        return self.find_one(lambda item: item.get("id") == item_id)


    def add(self, data):
       

        def _add(items):
            new_item = self._prepare_new(items, data)
            items.append(new_item)
            return new_item

        return self._storage.update(self.collection, _add)

    def remove(self, predicate):

        def _remove(items):
            before = len(items)
            items[:] = [item for item in items if not predicate(item)]
            return before - len(items)

        return self._storage.update(self.collection, _remove)

    
    def _prepare_new(self, items, data):
        
        next_id = max((item.get("id", 0) for item in items), default=0) + 1
        return {"id": next_id, **data}


class ProductRepository(JsonRepository):
    collection = "products"

    def by_category(self, category):
        wanted = category.strip().lower()
        return self.find(lambda p: str(p.get("category", "")).lower() == wanted)


class CategoryRepository(JsonRepository):
    collection = "categories"

    def get_by_name(self, name):
        wanted = name.strip().lower()
        return self.find_one(lambda c: str(c.get("name", "")).lower() == wanted)

    def remove_by_name(self, name):
        wanted = name.strip().lower()
        return self.remove(lambda c: str(c.get("name", "")).lower() == wanted)

    def remove_by_id(self, category_id):
        return self.remove(lambda c: c.get("id") == category_id)


class FavoriteRepository(JsonRepository):
    collection = "favorites"

    def exists(self, user_id, product_id):
        return self.find_one(self._matches(user_id, product_id)) is not None

    def remove_pair(self, user_id, product_id):
        return self.remove(self._matches(user_id, product_id))

    def _prepare_new(self, items, data):
       
        return dict(data)

    @staticmethod
    def _matches(user_id, product_id):
        return lambda f: f.get("user_id") == user_id and f.get("product_id") == product_id
