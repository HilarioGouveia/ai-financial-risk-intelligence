from pathlib import Path

def test_theme_and_cards_are_integrated():
    root = Path(__file__).resolve().parents[1]
    app = (root / 'dashboard/t121_app.py').read_text(encoding='utf-8')
    theme = (root / 'dashboard/components/theme.py').read_text(encoding='utf-8')
    cards = (root / 'dashboard/components/metric_cards.py').read_text(encoding='utf-8')
    assert 'st.navigation(pages' in app and 'page.run()' in app
    assert 'apply_theme()' in app and 'sidebar_brand()' in app
    assert 'executive_cards(report)' in app
    assert 'CreditRiskAnalystAgent().analyze(applicant)' in app
    for color in ('#0B1220','#101B30','#192842','#2563EB'):
        assert color in theme
    assert 'escape(str(value))' in cards
    assert "review is not True" in cards
