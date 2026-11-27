"""System tray for the native PyQt6 mixer window."""
from PyQt6.QtWidgets import QMenu, QMessageBox, QSystemTrayIcon


class MixerTray(QSystemTrayIcon):
    def __init__(self, native, config):
        super().__init__(native.windowIcon(), native)
        self.window = native
        self.config = config
        self.quitting = False
        self.setToolTip('FFADO WebMixer')
        menu = QMenu(native)
        menu.addAction('Show Mixer', self.restore)
        menu.addAction('Quit', self.quit_mixer)
        self.setContextMenu(menu)
        self.activated.connect(self.on_activation)
        native.windowIconChanged.connect(self.setIcon)

    def on_activation(self, reason):
        if reason == self.ActivationReason.Trigger:
            self.restore()

    def restore(self):
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()
        self.hide()

    def quit_mixer(self):
        self.quitting = True
        self.window.close()

    def start_hidden(self):
        if self.config.settings.get('start_minimized_to_tray') and self.isSystemTrayAvailable():
            self.show()
            return True
        return False

    def on_close(self):
        """Returning False vetoes pywebview's window and server teardown."""
        if self.quitting or not self.isSystemTrayAvailable():
            return True
        choice = self.config.settings.get('close_to_tray')
        if choice is None:
            dialog = QMessageBox(self.window)
            dialog.setWindowTitle('Close FFADO WebMixer')
            dialog.setText('What should happen when you close the mixer window?')
            dialog.setInformativeText('You can change this later in General settings.')
            tray = dialog.addButton('Minimize to Tray', QMessageBox.ButtonRole.ActionRole)
            quit_button = dialog.addButton('Quit', QMessageBox.ButtonRole.AcceptRole)
            cancel = dialog.addButton(QMessageBox.StandardButton.Cancel)
            dialog.setEscapeButton(cancel)
            dialog.exec()
            if dialog.clickedButton() not in (tray, quit_button):
                return False
            choice = dialog.clickedButton() == tray
            try:
                with self.config._save_lock:
                    previous = self.config.settings.get('close_to_tray')
                    self.config.settings['close_to_tray'] = choice
                    try:
                        self.config.save()
                    except OSError:
                        if previous is None:
                            self.config.settings.pop('close_to_tray')
                        else:
                            self.config.settings['close_to_tray'] = previous
                        raise
            except OSError as exc:
                QMessageBox.warning(self.window, 'Could not save close preference', str(exc))
        if choice and self.isSystemTrayAvailable():
            self.show()
            self.window.hide()
            return False
        return True
