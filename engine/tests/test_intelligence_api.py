"""Contract checks for complete, filtered, stateless synergy pages."""

import pytest
from fastapi.testclient import TestClient

from app.api.analyze import get_analyze_card_catalog
from app.api.intelligence import CHAIN_LIMIT, chains_for_page
from app.api.samples import get_sample_card_catalog, get_sample_deck
from app.card_intel.signals import profile
from app.card_intel.strategy import FAMILY, Link, graph, inspect_deck
from app.importers.resolver import CardResolver
from app.main import create_app

URL = "/api/v1/intelligence/links"


@pytest.fixture
def client():
    app = create_app()
    app.dependency_overrides[get_analyze_card_catalog] = get_sample_card_catalog
    with TestClient(app) as session:
        yield session


def sample():
    cmd, main, *_ = CardResolver(get_sample_card_catalog()).resolve_deck(
        get_sample_deck("precon_simic").to_parsed_deck()
    )
    preview = inspect_deck(cmd, main)
    payload = {"commanders": [c.name for c in cmd], "mainboard": [c.name for c in main]}
    return payload, preview


def test_reassemble_pages_and_recover_missing_card_links(client):
    payload, preview = sample()
    full = graph(preview.profiles, limit=None).links
    assert len(full) == preview.total_links > len(preview.links) == 120
    pages = []
    for offset in range(0, len(full) + 71, 71):
        result = client.post(URL, json=dict(payload, offset=offset, limit=71))
        assert result.status_code == 200
        data = result.json()
        assert data["total_matching_links"] == len(full)
        pages.extend(data["links"])
    assert pages == [link.model_dump() for link in full]
    assert pages[:120] == [link.model_dump() for link in preview.links]

    hidden = full[-1]
    family = FAMILY.get(hidden.channel, hidden.channel)
    request = dict(payload, card_name=hidden.target.lower(), archetype=family, limit=500)
    response = client.post(URL, json=request).json()
    expected = [
        link.model_dump()
        for link in full
        if hidden.target in (link.source, link.target)
        and FAMILY.get(link.channel, link.channel) == family
    ]
    assert response["links"] == expected
    assert hidden.model_dump() in expected
    assert response["total_matching_links"] == len(expected)
    request["mainboard"].reverse()
    assert client.post(URL, json=request).json() == response


def test_count_channels_separately_from_distinct_pairs():
    consumer = profile(
        dict(
            name="Payoff",
            oracle_text="Whenever you cast or copy an instant or sorcery spell, draw a card.",
        ),
        True,
    )
    sources = [
        profile(dict(name=str(i), type_line="Instant", oracle_text="Copy target instant spell."))
        for i in range(3)
    ]
    result = graph([consumer, *sources], limit=2)
    strategy = result.strategies[0]
    assert strategy.edge_count == 3
    assert strategy.untruncated_edge_count == 6
    assert strategy.truncated_link_count == 4


def test_bounded_chains_cross_pages_and_exclude_cycles():
    def link(a, b):
        return Link(source=a, target=b, channel="token")

    ab = link("a", "b")
    bc = link("b", "c")
    links = [ab, bc, bc, link("b", "a")]
    assert chains_for_page(links, [ab]) == ([("a", "b", "c")], False)
    assert chains_for_page(links, [bc]) == ([("a", "b", "c")], False)
    dense = [link(str(i), str(j)) for i in range(20) for j in range(20) if i != j]
    chains, truncated = chains_for_page(dense, dense)
    assert truncated and len(set(chains)) == CHAIN_LIMIT


@pytest.mark.parametrize(
    "changes",
    [
        {"limit": 501},
        {"limit": 0},
        {"offset": -1},
        {"card_name": "Outside"},
        {"mainboard": ["Sol Rng"]},
        {"mainboard": ["  "]},
        {"mainboard": []},
        {"mainboard": ["Island"] * 101},
        {"commanders": ["a", "b", "c"]},
    ],
)
def test_bad_input(client, changes):
    payload = {"commanders": [], "mainboard": ["Sol Ring"]}
    assert client.post(URL, json=payload | changes).status_code == 422


def test_no_matches_is_valid(client):
    response = client.post(URL, json={"commanders": [], "mainboard": ["Sol Ring"]})
    assert response.json() == {
        "total_matching_links": 0,
        "links": [],
        "two_hop_chains": [],
        "chains_truncated": False,
    }
