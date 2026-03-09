from favorites.models import Favorite


def add_to_favorites(note, user) -> Favorite:
    favorite, _ = Favorite.objects.get_or_create(note=note, user=user)
    return favorite


def remove_from_favorites(note, user) -> None:
    Favorite.objects.filter(note=note, user=user).delete()
