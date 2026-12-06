from faster_whisper import WhisperModel
model = WhisperModel("tiny", device="cpu", compute_type="int8")
segments, info = model.transcribe("E:\\Jarvis\\data\\enroll-phone.wav")
print("TRANSCRIPT-LANG=" + info.language + " prob=" + str(round(info.language_probability, 2)))
text = " ".join([s.text for s in segments])
print("TRANSCRIPT: " + text)
