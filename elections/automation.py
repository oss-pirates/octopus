def update_related_candidates(person):
    for candidate in person.candidate_set.filter(candidates_list__is_frozen=False):
        candidate.save()


def update_related_agents(person):
    for candidates_list in person.agents.filter(is_frozen=False):
        candidates_list.save()
    for candidates_list in person.agent_substitutes.filter(is_frozen=False):
        candidates_list.save()
