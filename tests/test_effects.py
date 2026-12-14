from effects import scramble


def test_default_is_mono_paragraph_without_tab_stop():
    assert scramble("A") == '<p class="mono" data-scramble>A</p>'


def test_span_without_class():
    assert scramble("A", "span", "") == "<span data-scramble>A</span>"
