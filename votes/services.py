from votes.models import Vote


def apply_vote(note, user, value: int) -> Vote:
    vote, created = Vote.objects.get_or_create(
        note=note,
        user=user,
        defaults={"value": value},
    )
    if not created and vote.value != value:
        vote.value = value
        vote.save(update_fields=("value",))
    return vote
