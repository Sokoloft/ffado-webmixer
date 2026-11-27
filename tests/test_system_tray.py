"""Exercise the native close dialog and window lifecycle without a panel."""
import pytest

from ffado_webmixer.config import Config


@pytest.fixture
def mixer(tmp_path, monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    widgets = pytest.importorskip('PyQt6.QtWidgets')
    from ffado_webmixer.system_tray import MixerTray

    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = widgets.QMainWindow()
    config = Config(tmp_path / 'config.json')
    tray = MixerTray(window, config)
    monkeypatch.setattr(tray, 'isSystemTrayAvailable', lambda: True)
    return app, window, tray, config


@pytest.mark.parametrize('button,choice', [('Minimize to Tray', True), ('Quit', False), ('Cancel', None)])
def test_first_close(mixer, button, choice):
    from PyQt6.QtCore import QTimer

    app, window, tray, config = mixer
    window.show()

    def choose():
        dialog = app.activeModalWidget()
        next(b for b in dialog.buttons() if b.text().replace('&', '') == button).click()

    QTimer.singleShot(0, choose)
    assert tray.on_close() == (choice is False)
    saved = Config(config.path)
    saved.load()
    assert saved.settings.get('close_to_tray') is choice
    assert tray.isVisible() == (choice is True)
    if choice:
        assert not window.isVisible()
        tray.activated.emit(tray.ActivationReason.Trigger)
        assert window.isVisible()
        assert not tray.isVisible()
        assert tray.on_close() is False
        tray.contextMenu().actions()[-1].trigger()
        assert tray.on_close() is True


def test_start_hidden_requires_preference_and_tray_host(mixer, monkeypatch):
    _, window, tray, config = mixer
    assert not tray.start_hidden()
    config.settings['start_minimized_to_tray'] = True
    assert tray.start_hidden()
    assert not window.isVisible()
    assert tray.isVisible()
    tray.contextMenu().actions()[0].trigger()
    assert window.isVisible()
    monkeypatch.setattr(tray, 'isSystemTrayAvailable', lambda: False)
    assert not tray.start_hidden()
    config.settings['close_to_tray'] = True
    assert tray.on_close() is True
