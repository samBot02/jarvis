import html
import json
import subprocess
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSettings
from PySide6.QtGui import QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QListWidget, QTextBrowser, QPlainTextEdit, QComboBox,
    QFileDialog, QMessageBox, QCheckBox)
from core import Client, Store, MODEL

class Worker(QThread):
    chunk = Signal(str)
    error = Signal(str)
    result = Signal(object)
    def __init__(self, task):
        super().__init__()
        self.task = task
    def run(self):
        try:
            self.task(self)
        except Exception as exc:
            self.error.emit(str(exc))

STYLE = '''
QWidget { background:#0b111c; color:#d8e3f4; font-family:"Segoe UI"; font-size:14px; }
QLabel#brand { color:#5de4d6; font-size:27px; font-weight:700; letter-spacing:4px; }
QLabel#title {font-size:28px; font-weight:600;}
QLabel#muted {color:#8194af; font-size:12px;}
QLabel#status {color:#5de4d6; background:#142632; border-radius:10px; padding:10px;}
QListWidget { background:#101a29; border:0; border-radius:12px; padding:6px; }
QListWidget::item {padding:13px 7px; border-radius:6px;}
QListWidget::item:selected {background:#21394a; color:#72efdf;}
QPushButton { background:#1a2a3f; border:1px solid #2b4057; padding:11px 15px; border-radius:8px; }
QPushButton:hover {background:#27435a;}
QPushButton:disabled {color:#637083; background:#152031;}
QPushButton#send {background:#55dacb; color:#07232b; font-weight:700; border:0;}
QPlainTextEdit,QTextBrowser {background:#101a29; border:1px solid #25364a; border-radius:12px; padding:14px; selection-background-color:#2b6175;}
QComboBox {background:#162335; padding:9px; border:1px solid #2b4057; border-radius:6px;}
QCheckBox {spacing:8px;} QSplitter::handle {background:#25364a;}
'''

class Window(QMainWindow):
    def __init__(self, store=None):
        super().__init__()
        self.setWindowTitle('JARVIS • Local intelligence')
        self.resize(1220, 820)
        self.setMinimumSize(900, 650)
        self.store = store or Store()
        self.client = Client()
        self.settings = QSettings('JarvisLocal', 'Desktop')
        self.jobs = []
        self.active = None
        self.speaker = None
        self.chat = None
        self.answer = ''
        self.attached = ''
        root = QWidget(); self.setCentralWidget(root)
        layout = QHBoxLayout(root); layout.setContentsMargins(24,24,24,24); layout.setSpacing(24)
        side = QVBoxLayout(); layout.addLayout(side, 2)
        brand = QLabel('J A R V I S'); brand.setObjectName('brand'); side.addWidget(brand)
        subtitle = QLabel('PERSONAL INTELLIGENCE / LOCAL'); subtitle.setObjectName('muted'); side.addWidget(subtitle)
        self.new_button = self.button('+  New conversation', self.new_chat); side.addWidget(self.new_button)
        self.list = QListWidget(); side.addWidget(self.list, 1); self.list.currentRowChanged.connect(self.select)
        self.export_button = self.button('Export conversation', self.export); side.addWidget(self.export_button)
        self.delete_button = self.button('Delete conversation', self.delete); side.addWidget(self.delete_button)
        side.addWidget(QLabel('INFERENCE ENGINE'))
        self.model = QComboBox(); self.model.setEditable(True); self.model.addItem(str(self.settings.value('model', MODEL))); side.addWidget(self.model)
        self.refresh_button = self.button('Check connection', self.check); side.addWidget(self.refresh_button)
        self.status = QLabel('Checking local Ollama…'); self.status.setWordWrap(True); self.status.setObjectName('status'); side.addWidget(self.status)
        note = QLabel('127.0.0.1 · 4K context\nNo cloud API keys\nHistory stays on this device'); note.setObjectName('muted'); side.addWidget(note)
        main = QVBoxLayout(); layout.addLayout(main, 6)
        title = QLabel('Your ideas. Your machine.'); title.setObjectName('title'); main.addWidget(title)
        sub = QLabel('Think through a problem, write something great, or build what comes next.'); sub.setObjectName('muted'); main.addWidget(sub)
        self.view = QTextBrowser(); self.view.setOpenLinks(False); self.view.setOpenExternalLinks(False); main.addWidget(self.view,1)
        self.info = QLabel('Ready • Ctrl+Enter to send'); self.info.setObjectName('muted'); main.addWidget(self.info)
        self.input = QPlainTextEdit(); self.input.setPlaceholderText('Ask JARVIS anything…'); self.input.setMaximumHeight(125); main.addWidget(self.input)
        actions = QHBoxLayout(); main.addLayout(actions)
        self.attach_button = self.button('Attach text', self.attach); actions.addWidget(self.attach_button)
        self.mic = self.button('Record 8 seconds', self.record); actions.addWidget(self.mic)
        self.voice = QCheckBox('Speak replies'); actions.addWidget(self.voice)
        actions.addStretch()
        self.stop_button = self.button('Stop', self.stop); self.stop_button.setEnabled(False); actions.addWidget(self.stop_button)
        self.send_button = self.button('Send  ↗', self.send); self.send_button.setObjectName('send'); actions.addWidget(self.send_button)
        QShortcut(QKeySequence('Ctrl+Return'), self, activated=self.send)
        self.refresh_chats()
        if self.list.count(): self.list.setCurrentRow(0); self.select(0)
        else: self.new_chat()
        QTimer.singleShot(0, self.check)
    def button(self, text, callback):
        button = QPushButton(text); button.clicked.connect(callback); return button
    def job(self, worker):
        self.jobs.append(worker)
        worker.finished.connect(lambda: self.jobs.remove(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()
    def refresh_chats(self):
        self.list.blockSignals(True); self.list.clear()
        self.rows = self.store.chats()
        self.list.addItems([title for _,title in self.rows])
        for i,(identifier,_) in enumerate(self.rows):
            if identifier == self.chat: self.list.setCurrentRow(i)
        self.list.blockSignals(False)
    def new_chat(self):
        if self.active: return
        self.chat = self.store.new(); self.refresh_chats(); self.render()
        self.input.clear(); self.attached = ''
    def select(self, row):
        if row >= 0 and not self.active:
            self.chat = self.rows[row][0]; self.attached = ''; self.input.clear(); self.render()
    def render(self):
        messages = self.store.messages(self.chat) if self.chat else []
        if self.active: messages += [dict(role='assistant', content=self.answer or 'Working…')]
        if not messages:
            self.view.setHtml('<div style="padding:35px"><p style="color:#5de4d6;font-size:14px">SYSTEM READY</p><h1>Hello. What shall we work on?</h1><p style="color:#90a4c0">Your assistant runs entirely on your desktop.</p><br><h3>Make a plan</h3><p>Break a big idea into practical next steps.</p><h3>Write and refine</h3><p>Draft an email, explain a topic, or improve your code.</p><h3>Explore a document</h3><p>Attach a short text file and ask questions about it.</p></div>'); return
        parts = []
        for m in messages:
            name = 'YOU' if m['role']=='user' else 'JARVIS'
            parts.append(f'<p style="color:#5de4d6;font-weight:700">{name}</p><p style="white-space:pre-wrap;line-height:150%">{html.escape(m["content"])}</p><hr>')
        self.view.setHtml(''.join(parts))
        self.view.moveCursor(QTextCursor.MoveOperation.End)
    def busy(self, value):
        for widget in (self.list,self.new_button,self.delete_button,self.attach_button,self.mic,self.send_button,self.model): widget.setEnabled(not value)
        self.stop_button.setEnabled(value)
    def send(self):
        text = self.input.toPlainText().strip()
        if self.active or not text: return
        if len((text+self.attached).encode('utf-8')) > 8000:
            self.info.setText('Please shorten the message and attachment to 8 KB combined.'); return
        model = self.model.currentText().strip()
        if not model: return
        self.settings.setValue('model',model)
        if self.attached: text += '\n\n<reference_document>\n'+self.attached+'\n</reference_document>'
        self.store.add(self.chat,'user',text); self.input.clear(); self.attached=''; self.refresh_chats()
        messages = self.store.messages(self.chat)
        def task(worker):
            for chunk in self.client.stream(messages, model, worker.isInterruptionRequested): worker.chunk.emit(chunk)
        worker = Worker(task); self.active=worker; self.answer=''; self.failed=False
        worker.chunk.connect(self.receive); worker.error.connect(self.fail); worker.finished.connect(self.complete)
        self.busy(True); self.info.setText('Generating locally… First load can take a minute.'); self.render(); self.job(worker)
    def receive(self, text):
        self.answer += text; self.render()
    def fail(self, error):
        self.failed=True; self.info.setText('Request failed: '+error+' — Check Ollama and the installed model.')
    def complete(self):
        stopped = self.active.isInterruptionRequested()
        if self.answer:
            self.store.add(self.chat,'assistant',self.answer + ('\n[Response interrupted]' if stopped or self.failed else ''))
        if not self.failed: self.info.setText('Stopped.' if stopped else 'Ready • Saved on this device')
        self.active=None; self.busy(False); self.render()
        if self.voice.isChecked() and self.answer and not stopped and not self.failed: self.speak(self.answer)
    def stop(self):
        if self.active:
            self.active.requestInterruption(); self.info.setText('Stopping at the next response chunk…')
        if self.speaker and self.speaker.poll() is None: self.speaker.terminate()
    def check(self):
        self.refresh_button.setEnabled(False)
        worker=Worker(lambda w:w.result.emit(self.client.models()))
        worker.result.connect(self.models_ready)
        worker.error.connect(lambda e:self.status.setText('Ollama offline\nStart Ollama, then check again.'))
        worker.finished.connect(lambda:self.refresh_button.setEnabled(True)); self.job(worker)
    def models_ready(self, models):
        selected=self.model.currentText(); self.model.clear(); self.model.addItems(models)
        if selected not in models: self.model.addItem(selected)
        self.model.setCurrentText(selected)
        self.status.setText('Ollama connected\n'+str(len(models))+' local model(s)' + ('\nSelected model not installed.' if selected not in models else ''))
    def attach(self):
        path,_=QFileDialog.getOpenFileName(self,'Attach a short text file','','Text (*.txt *.md *.py *.js *.json *.csv)')
        if not path: return
        try:
            if Path(path).stat().st_size>6000: raise ValueError('Choose a text file smaller than 6 KB.')
            self.attached=Path(path).read_text(encoding='utf-8'); self.info.setText('Attached: '+Path(path).name+' • included with your next message')
        except Exception as e: QMessageBox.warning(self,'Attachment',str(e))
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Export conversation','jarvis-chat.json','JSON (*.json)')
        if path:
            try: Path(path).write_text(json.dumps(self.store.messages(self.chat),ensure_ascii=False,indent=2),encoding='utf-8')
            except OSError as e: QMessageBox.warning(self,'Export failed',str(e))
    def delete(self):
        if QMessageBox.question(self,'Delete conversation','Delete this conversation from this device?') == QMessageBox.StandardButton.Yes:
            self.store.delete(self.chat); self.refresh_chats()
            if self.list.count(): self.list.setCurrentRow(0); self.select(0)
            else: self.new_chat()
    def record(self):
        self.mic.setEnabled(False); self.info.setText('Voice: loading local recognizer, then recording for 8 seconds…')
        def task(w):
            import sounddevice as sd
            from faster_whisper import WhisperModel
            recognizer=WhisperModel('base.en',device='cpu',compute_type='int8',local_files_only=True)
            w.chunk.emit('Listening for 8 seconds…')
            audio=sd.rec(8*16000,samplerate=16000,channels=1,dtype='float32'); sd.wait()
            w.chunk.emit('Transcribing locally…')
            segments,_=recognizer.transcribe(audio.flatten(),language='en')
            w.result.emit(' '.join(s.text for s in segments).strip())
        worker=Worker(task); worker.chunk.connect(self.info.setText)
        worker.result.connect(lambda text:(self.input.insertPlainText(text),self.info.setText('Transcript ready — review and send.')))
        worker.error.connect(lambda e:self.info.setText('Voice unavailable. Run setup-voice.bat first. '+str(e)))
        worker.finished.connect(lambda:self.mic.setEnabled(self.active is None)); self.job(worker)
    def speak(self,text):
        if self.speaker and self.speaker.poll() is None: self.speaker.terminate()
        self.speaker=subprocess.Popen([sys.executable,str(Path(__file__).with_name('voice.py'))],stdin=subprocess.PIPE,text=True)
        self.speaker.stdin.write(text); self.speaker.stdin.close()
    def closeEvent(self,event):
        if any(w.isRunning() for w in self.jobs):
            self.stop(); QMessageBox.information(self,'Please wait','A local request is still finishing. Try closing again shortly.'); event.ignore(); return
        if self.speaker and self.speaker.poll() is None: self.speaker.terminate()
        self.store.db.close(); event.accept()

if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
    window=Window(); window.show(); sys.exit(app.exec())
