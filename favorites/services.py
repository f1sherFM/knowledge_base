from favorites.models import Favorite


def add_to_favorites(note, user) -> tuple[Favorite, bool]:
    return Favorite.objects.get_or_create(note=note, user=user)


def remove_from_favorites(note, user) -> None:
    Favorite.objects.filter(note=note, user=user).delete()
