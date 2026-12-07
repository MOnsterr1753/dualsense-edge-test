@echo off
rem %~sdp0 = krotka sciezka 8.3 (pelna jest za dluga dla DLL PortAudio)
start "" "%~sdp0.venv\Scripts\pythonw.exe" "%~sdp0pad_test.py"
