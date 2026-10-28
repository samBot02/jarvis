"""Speech synthesis in an isolated process using installed operating-system voices."""
import sys
import pyttsx3
engine = pyttsx3.init()
engine.setProperty('rate', 180)
engine.say(sys.stdin.read())
engine.runAndWait()
