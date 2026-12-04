import json
import platform
import queue
import re
import sys
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

VERSION = "2.0rc10 GUI"
ADDRESS_SPACE_SIZE = 65536
# Resolves bundled files both from source and from a PyInstaller one-file executable.
def ResourcePath(Name):
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / Name


BLOCK_SIZE = 128
BAUDRATE = 115200
TERMINAL_LINE_LIMIT = 2000
TRACE_PREVIEW_SIZE = 48
MEMORY_TYPES = {
    "2716": (2048, b":ini16\r\n"),
    "2732": (4096, b":ini32\r\n"),
    "2764": (8192, b":ini64\r\n"),
    "2864": (8192, b":iniE64\r\n"),
    "27128": (16384, b":ini128\r\n"),
    "27256": (32768, b":ini256\r\n"),
    "28256": (32768, b":iniE256\r\n"),
    "27512": (65536, b":ini512\r\n"),
}


def LoadImage(Filename, StartAddress, MemoryType):
    Capacity = MEMORY_TYPES[MemoryType][0]
    Memory = {}
    Raw = Path(Filename).read_bytes()
    if not Raw:
        raise ValueError("Image file is empty")
    if Path(Filename).suffix.lower() in (".hex", ".ihx"):
        BaseAddress = 0
        EOF = False
        for LineNumber, Line in enumerate(Raw.decode("ascii").splitlines(), 1):
            Line = Line.strip()
            if not Line or Line.startswith(("#", ";")):
                continue
            if EOF or not Line.startswith(":"):
                raise ValueError(f"Invalid Intel HEX record at line {LineNumber}")
            Encoded = Line[1:]
            if len(Encoded) % 2 or any(Char not in "0123456789abcdefABCDEF" for Char in Encoded):
                raise ValueError(f"Invalid HEX data at line {LineNumber}")
            Record = bytes.fromhex(Encoded)
            if len(Record) < 5 or len(Record) != Record[0] + 5 or sum(Record) & 255:
                raise ValueError(f"Invalid HEX length/checksum at line {LineNumber}")
            Address = int.from_bytes(Record[1:3], "big")
            Kind = Record[3]
            Payload = Record[4:-1]
            if Kind == 0:
                Address += BaseAddress
                if Address + len(Payload) > Capacity:
                    raise ValueError("HEX data exceeds the selected memory capacity")
                for Offset, Value in enumerate(Payload):
                    Location = Address + Offset
                    if Location in Memory and Memory[Location] != Value:
                        raise ValueError(f"Conflicting HEX data at 0x{Location:04X}")
                    Memory[Location] = Value
            elif Kind == 1 and not Payload and Address == 0:
                EOF = True
            elif Kind in (2, 4) and len(Payload) == 2 and Address == 0:
                BaseAddress = int.from_bytes(Payload, "big") << (4 if Kind == 2 else 16)
            elif Kind in (3, 5) and len(Payload) == 4 and Address == 0:
                continue
            else:
                raise ValueError(f"Unsupported/invalid HEX record at line {LineNumber}")
        if not EOF:
            raise ValueError("Intel HEX file is missing its EOF record")
        Format = "Intel HEX"
    else:
        Address = int(StartAddress.strip(), 16)
        if Address < 0 or Address + len(Raw) > Capacity:
            raise ValueError("Binary image exceeds the selected memory capacity")
        Memory = dict(enumerate(Raw, Address))
        Format = "Binary"
    if not Memory:
        raise ValueError("Image contains no data")
    return Format, Memory


def BuildPackets(Memory, MemoryType, SaveSPI):
    if MemoryType == "28256":
        Memory = {Address + (16384 if Address >= 16384 else 0): Value
                  for Address, Value in Memory.items()}
    Limit = 512 if SaveSPI else (1024 if platform.system() == "Darwin" else 2048)
    Blocks = sorted({Address // BLOCK_SIZE for Address in Memory})
    Packets = []
    Start = Previous = Blocks[0] * BLOCK_SIZE
    Size = BLOCK_SIZE
    for Block in Blocks[1:]:
        Address = Block * BLOCK_SIZE
        if Address != Previous + BLOCK_SIZE or Size + BLOCK_SIZE > Limit:
            Packets.append((Start, bytes(Memory.get(Location, 255)
                                        for Location in range(Start, Start + Size))))
            Start, Size = Address, 0
        Size += BLOCK_SIZE
        Previous = Address
    Packets.append((Start, bytes(Memory.get(Location, 255)
                                for Location in range(Start, Start + Size))))
    return Packets


class NGSession:
    def __init__(self):
        self.Events = queue.Queue()
        self.Requests = queue.Queue()
        self.Cancelled = threading.Event()
        self.Port = None
        self.Thread = threading.Thread(target=self._Run, daemon=True)
        self.Thread.start()

    def Submit(self, Operation, Value=None):
        self.Requests.put((Operation, Value))

    def Close(self):
        self.Cancelled.set()
        self.Submit("close")

    def _Log(self, Message):
        self.Events.put(("log", Message))

    def _Trace(self, Direction, Packet):
        if Packet:
            Preview = Packet[:TRACE_PREVIEW_SIZE]
            ASCII = "".join(chr(Value) if 32 <= Value < 127 else "." for Value in Preview)
            Stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            Suffix = " ..." if len(Packet) > len(Preview) else ""
            self._Log(f"{Stamp} {Direction} [{len(Packet)}] {Preview.hex(' ').upper()}{Suffix}  {ASCII}")

    def _Write(self, Packet):
        if self.Cancelled.is_set():
            raise RuntimeError("Operation cancelled")
        Count = self.Port.write(Packet)
        self._Trace("TX", Packet[:Count])
        if Count != len(Packet):
            raise RuntimeError("Incomplete serial write")

    def _ReadLine(self, Timeout=3):
        Deadline = time.monotonic() + Timeout
        Response = bytearray()
        while time.monotonic() < Deadline:
            if self.Cancelled.is_set():
                raise RuntimeError("Operation cancelled")
            Packet = self.Port.read(1)
            Response.extend(Packet)
            if Packet == b"\n":
                self._Trace("RX", bytes(Response))
                return bytes(Response)
            if len(Response) > 4096:
                raise RuntimeError("Serial response is too long")
        self._Trace("RX", bytes(Response))
        raise RuntimeError("Timed out waiting for the emulator")

    def _Command(self, Command):
        self._Write(Command)
        Response = self._ReadLine()
        Text = Response.decode("ascii", errors="replace").strip()
        self._Log(Text)
        if not Text or any(Token in Text.upper() for Token in ("ERROR", "NACK", "FAIL")):
            raise RuntimeError(f"Command rejected: {Text}")
        return Response

    def _Connect(self, PortName):
        import serial

        self._Disconnect()
        self.Port = serial.Serial(PortName, BAUDRATE, timeout=0.2, write_timeout=3)
        if self.Cancelled.wait(2):
            raise RuntimeError("Operation cancelled")
        Deadline = time.monotonic() + 4
        while time.monotonic() < Deadline:
            if self.Cancelled.is_set():
                raise RuntimeError("Operation cancelled")
            Banner = self.Port.readline()
            self._Trace("RX", Banner)
            if not Banner:
                break
        self.Port.reset_input_buffer()
        Deadline = time.monotonic() + 60
        while True:
            self._Write(b":EMUOFF\r\n")
            Response = self._ReadLine()
            if b"HW: " in Response:
                self._Log(Response.decode("ascii", errors="replace").strip())
                break
            if b".." not in Response:
                raise RuntimeError("NG synchronization failed; check firmware and port")
            self._Log("Waiting for SPI autoload...")
            while b".." in Response:
                if time.monotonic() >= Deadline:
                    raise RuntimeError("SPI autoload timed out")
                Response = self._ReadLine()
            if self.Cancelled.wait(2):
                raise RuntimeError("Operation cancelled")
            self.Port.reset_input_buffer()
        self.Events.put(("connected", PortName))
        self._Log("Connected; emulation is disabled")

    def _Disconnect(self):
        if self.Port is not None:
            self.Port.close()
            self.Port = None
        self.Events.put(("connected", None))

    def _Program(self, Options):
        Format, Memory = LoadImage(Options["file"], Options["address"], Options["memory"])
        Packets = BuildPackets(Memory, Options["memory"], Options["spi"])
        self._Log(f"{Format}: {len(Memory)} bytes, 0x{min(Memory):04X}-0x{max(Memory):04X}")
        if Options["map"]:
            Blocks = {Address // BLOCK_SIZE for Address in Memory}
            for Start in range(0, ADDRESS_SPACE_SIZE // BLOCK_SIZE, 32):
                self._Log(f"0x{Start * BLOCK_SIZE:04X} " + " ".join(
                    "*" if Block in Blocks else "-" for Block in range(Start, Start + 32)))
        if self.Port is None:
            self._Connect(Options["port"])
        else:
            self._Command(b":EMUOFF\r\n")
        self._Command(b":iniSPI1\r\n" if Options["spi"] else b":iniSPI0\r\n")
        self._Command(b":iniAuto1\r\n" if Options["auto"] else b":iniAuto0\r\n")
        Started = time.monotonic()
        for Index, (Address, Payload) in enumerate(Packets, 1):
            self._Command(b":SBN\r\n" if Options["spi"] else b":DIR\r\n")
            self._Write(f"{Address}\n".encode("ascii"))
            self._Write(f"{len(Payload)}\n".encode("ascii"))
            self._Write(Payload)
            Response = self._ReadLine()
            Text = Response.decode("ascii", errors="replace").strip()
            if not Text or any(Token in Text.upper() for Token in ("ERROR", "NACK", "FAIL")):
                raise RuntimeError(f"Transfer rejected at 0x{Address:04X}: {Text}")
            self.Events.put(("progress", Index * 100 / len(Packets)))
        self._Command(MEMORY_TYPES[Options["memory"]][1])
        self._Command(b":EMUON\r\n")
        self._Log(f"Upload completed in {time.monotonic() - Started:.2f}s; emulation enabled")

    def _Run(self):
        while True:
            Operation, Value = self.Requests.get()
            try:
                if Operation == "close":
                    self._Disconnect()
                    return
                if Operation == "connect":
                    self._Connect(Value)
                elif Operation == "disconnect":
                    self._Disconnect()
                elif Operation == "program":
                    self._Program(Value)
                elif Operation == "command":
                    if self.Port is None:
                        raise RuntimeError("Connect to the emulator first")
                    self._Command(Value)
            except Exception as Error:
                self._Log(f"ERROR: {Error}")
                self.Events.put(("error", str(Error)))
                self._Disconnect()
            finally:
                self.Events.put(("done", None))


class NGApplication:
    def __init__(self, Root):
        self.Root = Root
        self.Session = NGSession()
        self.Busy = False
        self.ConnectedPort = None
        self.Lines = deque(maxlen=TERMINAL_LINE_LIMIT)
        self.SettingsPath = Path.home() / ".eprom_emu_ng_gui.json"
        try:
            Settings = json.loads(self.SettingsPath.read_text(encoding="utf-8"))
            if not isinstance(Settings, dict):
                Settings = {}
        except (OSError, ValueError):
            Settings = {}
        self.Variables = {}
        for Key, Default in (("file", ""), ("address", "0x0000"), ("memory", "27512"),
                             ("port", ""), ("spi", False), ("auto", False), ("map", True)):
            VariableType = tk.BooleanVar if isinstance(Default, bool) else tk.StringVar
            self.Variables[Key] = VariableType(Root, value=Settings.get(Key, Default))
        if self.Variables["memory"].get() not in MEMORY_TYPES:
            self.Variables["memory"].set("27512")
        self.TerminalVisible = False
        self.PreviewTimer = None
        self.ImageValid = False
        self.ImageFields = {Key: tk.StringVar(value=Default) for Key, Default in (
            ("format", "Not loaded"), ("size", "-"), ("span", "-"), ("checksum", "-"))}
        self.Capacity = tk.StringVar()
        self.Result = tk.StringVar(value="Not started")
        self.Status = tk.StringVar(value="Waiting for an image.")
        Root.title(f"EPROM EMU NG - {VERSION}")
        self.AppIcon = tk.PhotoImage(file=str(ResourcePath("eprom.png")))
        Root.iconphoto(True, self.AppIcon)
        Root.protocol("WM_DELETE_WINDOW", self._Close)
        Root.configure(background="#F2F2F2")
        Root.option_add("*Font", ("Segoe UI", 10))
        Style = ttk.Style(Root)
        Style.theme_use("clam")
        Style.configure("TFrame", background="#F2F2F2")
        Style.configure("TLabel", background="#F2F2F2", foreground="#333333", font=("Segoe UI", 10))
        Style.configure("Panel.TFrame", background="#FFFFFF", borderwidth=1, relief="solid")
        Style.configure("Panel.TLabel", background="#FFFFFF")
        Style.configure("Heading.TLabel", background="#FFFFFF", foreground="#3583B5", font=("Segoe UI", 10, "bold"))
        Style.configure("Terminal.TLabel", foreground="#3583B5", font=("Segoe UI", 10, "bold"))
        Style.configure("TButton", padding=(10, 5), background="#E5E5E5", foreground="#333333", font=("Segoe UI", 10))
        Style.map("TButton", background=[("active", "#D8E8F0")], foreground=[("disabled", "#777777")])
        Style.configure("Accent.TButton", background="#3583B5", foreground="#FFFFFF")
        Style.map("Accent.TButton", background=[("disabled", "#D4DEE4"), ("active", "#286A91")],
                  foreground=[("disabled", "#777777"), ("!disabled", "#FFFFFF")])
        Style.configure("TEntry", fieldbackground="#FFFFFF", foreground="#333333", padding=3)
        Style.configure("TCombobox", fieldbackground="#FFFFFF", background="#3583B5", foreground="#333333",
                        arrowcolor="#FFFFFF", arrowsize=18, padding=3)
        Style.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF"), ("disabled", "#E6E6E6")],
                  foreground=[("disabled", "#777777"), ("readonly", "#333333")],
                  background=[("active", "#286A91"), ("!disabled", "#3583B5")])
        Style.configure("Panel.TCheckbutton", background="#FFFFFF", foreground="#333333", font=("Segoe UI", 10))
        Style.map("Panel.TCheckbutton", background=[("active", "#FFFFFF")])
        Style.configure("TProgressbar", background="#3583B5", troughcolor="#D9EAF3")
        Style.configure("Footer.TLabel", font=("Segoe UI", 9), foreground="#555555")
        self.Body = ttk.Frame(Root, padding=(18, 14, 18, 0))
        self.Body.pack(fill="both", expand=True)
        self.Body.columnconfigure(0, weight=1, minsize=580)
        self.Body.rowconfigure(0, weight=1)
        Controls = ttk.Frame(self.Body)
        Controls.grid(row=0, column=0, sticky="nsew")
        Header = ttk.Frame(Controls)
        Header.pack(fill="x", pady=(0, 8))
        ttk.Label(Header, text="EPROM EMU NG", font=("Segoe UI", 17, "bold")).pack(side="left")
        self.TerminalButton = ttk.Button(Header, text="Terminal", style="Accent.TButton", command=self._ToggleTerminal)
        self.TerminalButton.pack(side="right")
        self.Inputs = []
        Image = self._Section(Controls, "IMAGE FILE")
        ttk.Label(Image, text="File", style="Panel.TLabel", width=10).grid(row=1, column=0, sticky="w", pady=3)
        FileEntry = ttk.Entry(Image, textvariable=self.Variables["file"])
        FileEntry.grid(row=1, column=1, sticky="ew", padx=6)
        Browse = ttk.Button(Image, text="Browse", command=self._Browse)
        Browse.grid(row=1, column=2, padx=(4, 0))
        ttk.Label(Image, text="Address", style="Panel.TLabel").grid(row=2, column=0, sticky="w", pady=3)
        AddressEntry = ttk.Entry(Image, textvariable=self.Variables["address"], width=14)
        AddressEntry.grid(row=2, column=1, sticky="w", padx=6)
        self.Inputs.extend((FileEntry, Browse, AddressEntry))
        Connection = self._Section(Controls, "SERIAL CONNECTION")
        ttk.Label(Connection, text="Port", style="Panel.TLabel", width=10).grid(row=1, column=0, sticky="w")
        self.PortCombo = ttk.Combobox(Connection, textvariable=self.Variables["port"], state="readonly")
        self.PortCombo.grid(row=1, column=1, sticky="ew", padx=6)
        Refresh = ttk.Button(Connection, text="Refresh", command=self._RefreshPorts)
        Refresh.grid(row=1, column=2, padx=(4, 0))
        self.Inputs.append(Refresh)
        Loaded = self._Section(Controls, "LOADED IMAGE")
        for Row, (Key, Label) in enumerate((("format", "Format"), ("size", "Data size"),
                                           ("span", "Address span"), ("checksum", "File checksum")), 1):
            ttk.Label(Loaded, text=Label, style="Panel.TLabel", width=18).grid(row=Row, column=0, sticky="w", pady=1)
            ttk.Label(Loaded, textvariable=self.ImageFields[Key], style="Panel.TLabel").grid(row=Row, column=1, columnspan=2, sticky="w")
        Configuration = self._Section(Controls, "EPROM CONFIGURATION")
        ttk.Label(Configuration, text="EPROM", style="Panel.TLabel", width=18).grid(row=1, column=0, sticky="w")
        self.MemoryCombo = ttk.Combobox(Configuration, textvariable=self.Variables["memory"],
                                      values=list(MEMORY_TYPES), state="readonly", width=20)
        self.MemoryCombo.grid(row=1, column=1, columnspan=2, sticky="w")
        ttk.Label(Configuration, text="Capacity", style="Panel.TLabel").grid(row=2, column=0, sticky="w", pady=3)
        ttk.Label(Configuration, textvariable=self.Capacity, style="Panel.TLabel").grid(row=2, column=1, sticky="w")
        for Row, (Key, Label) in enumerate((("spi", "Save to SPI EEPROM"), ("auto", "Auto load from SPI on startup"),
                                            ("map", "Show data map")), 3):
            Check = ttk.Checkbutton(Configuration, text=Label, variable=self.Variables[Key], style="Panel.TCheckbutton")
            Check.grid(row=Row, column=0, columnspan=3, sticky="w", pady=1)
            self.Inputs.append(Check)
        Result = self._Section(Controls, "PROGRAMMING RESULT")
        ttk.Label(Result, text="Transfer", style="Panel.TLabel", width=18).grid(row=1, column=0, sticky="w")
        ttk.Label(Result, textvariable=self.Result, style="Panel.TLabel").grid(row=1, column=1, columnspan=2, sticky="w")
        ttk.Label(Controls, textvariable=self.Status, wraplength=560).pack(anchor="w", pady=(8, 4))
        self.Progress = ttk.Progressbar(Controls, maximum=100)
        self.Progress.pack(fill="x", pady=(2, 8))
        Actions = ttk.Frame(Controls)
        Actions.pack(fill="x", side="bottom", pady=(4, 0))
        self.ConnectButton = ttk.Button(Actions, text="Connect", command=self._Connect)
        self.ConnectButton.pack(side="left")
        self.ProgramButton = ttk.Button(Actions, text="Program", style="Accent.TButton", command=self._Program)
        self.ProgramButton.pack(side="right")
        ttk.Button(Actions, text="Close", command=self._Close).pack(side="right", padx=8)
        self.Terminal = ttk.Frame(self.Body, padding=(18, 0, 0, 0))
        self.Terminal.grid(row=0, column=1, sticky="nsew")
        self.Terminal.grid_remove()
        self.Terminal.columnconfigure(0, weight=1)
        self.Terminal.rowconfigure(1, weight=1)
        Toolbar = ttk.Frame(self.Terminal)
        Toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(Toolbar, text="TERMINAL", style="Terminal.TLabel").pack(side="left")
        ttk.Button(Toolbar, text="Clear", command=self._ClearTerminal).pack(side="right")
        ttk.Button(Toolbar, text="Save log...", command=self._SaveLog).pack(side="right", padx=5)
        self.Output = tk.Text(self.Terminal, state="disabled", wrap="none", width=60, height=20,
                              background="#202733", foreground="#E8EAED", font=("Consolas", 10), borderwidth=1)
        self.Output.grid(row=1, column=0, sticky="nsew")
        Scroll = ttk.Scrollbar(self.Terminal, command=self.Output.yview)
        Scroll.grid(row=1, column=1, sticky="ns")
        self.Output.configure(yscrollcommand=Scroll.set)
        Horizontal = ttk.Scrollbar(self.Terminal, orient="horizontal", command=self.Output.xview)
        Horizontal.grid(row=2, column=0, sticky="ew")
        self.Output.configure(xscrollcommand=Horizontal.set)
        self.Output.tag_configure("timestamp", foreground="#A6E22E")
        self.Output.tag_configure("direction", foreground="#FFD866", font=("Consolas", 10, "bold"))
        self.Output.tag_configure("hex", foreground="#FFB86C", font=("Consolas", 10, "bold"))
        self.Output.tag_configure("command", foreground="#E879F9", font=("Consolas", 10, "bold"))
        self.Output.tag_configure("payload", foreground="#65C8D0")
        self.Output.tag_configure("error", foreground="#FF6978")
        Commands = ttk.Frame(self.Terminal)
        Commands.grid(row=3, column=0, sticky="ew", pady=8)
        self.CommandButtons = []
        for Label, Command in (("Emulation OFF", b":EMUOFF\r\n"), ("Emulation ON", b":EMUON\r\n")):
            Button = ttk.Button(Commands, text=Label, command=lambda Packet=Command: self._Start("command", Packet))
            Button.pack(side="left", padx=3)
            self.CommandButtons.append(Button)
        Footer = ttk.Frame(Root, padding=(18, 10, 18, 10))
        Footer.pack(fill="x")
        LogoColumn = 82
        Footer.columnconfigure(0, minsize=LogoColumn)
        Footer.columnconfigure(1, weight=1)
        self.MGHLogo = tk.PhotoImage(file=str(ResourcePath("MGH.png")))
        self.DiginiLogo = tk.PhotoImage(file=str(ResourcePath("digini.png")))
        CreditLines = (
            ("NG software: Copyright (c) 2020 Kris Sekula - Apache License 2.0", (0, 0)),
            ("Includes software developed by Kris Sekula - http://mygeekyhobby.com", (0, 0)),
            ("Enhanced GUI: Copyright (c) 2026 Alain Royer - Digini", (8, 0)),
            ("https://www.apache.org/licenses/LICENSE-2.0 | Provided AS IS, without warranties.", (0, 0)),
        )
        Labels = []
        for Row, (Text, Pad) in enumerate(CreditLines):
            Label = ttk.Label(Footer, style="Footer.TLabel", text=Text)
            Label.grid(row=Row, column=1, sticky="w", pady=Pad)
            Labels.append(Label)
        # Placed rather than gridded so the logos never change the line spacing.
        ttk.Label(Footer, image=self.MGHLogo).place(in_=Labels[0], x=-LogoColumn, y=0, anchor="nw")
        ttk.Label(Footer, image=self.DiginiLogo).place(in_=Labels[2], x=-LogoColumn, y=0, anchor="nw")
        for Key in ("file", "address", "memory"):
            self.Variables[Key].trace_add("write", self._SchedulePreview)
        self._RefreshPorts()
        self._PreviewImage()
        self._UpdateControls()
        Root.update_idletasks()
        Height = max(740, Root.winfo_reqheight())
        Root.minsize(620, Height)
        Root.geometry(f"660x{Height}")
        self.CollapsedSize = (660, Height)
        Root.after(50, self._Poll)

    def _Section(self, Parent, Title):
        Section = ttk.Frame(Parent, style="Panel.TFrame", padding=(10, 6))
        Section.pack(fill="x", pady=4)
        Section.columnconfigure(1, weight=1)
        ttk.Label(Section, text=Title, style="Heading.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 5))
        return Section

    def _ToggleTerminal(self):
        Width, Height = self.Root.winfo_width(), self.Root.winfo_height()
        if self.TerminalVisible == False:
            self.CollapsedSize = (Width, Height)
            self.Body.columnconfigure(0, weight=0, minsize=Width - 36)
            self.Body.columnconfigure(1, weight=1)
            self.Terminal.grid()
            Width = min(Width + 580, self.Root.winfo_screenwidth() - 80)
            self.TerminalButton.configure(text="Hide terminal")
        else:
            self.Terminal.grid_remove()
            self.Body.columnconfigure(0, weight=1, minsize=580)
            self.Body.columnconfigure(1, weight=0)
            Width, Height = self.CollapsedSize
            self.TerminalButton.configure(text="Terminal")
        self.TerminalVisible = self.TerminalVisible == False
        Left = max(0, min(self.Root.winfo_x(), self.Root.winfo_screenwidth() - Width - 20))
        Top = max(0, min(self.Root.winfo_y(), self.Root.winfo_screenheight() - Height - 60))
        self.Root.geometry(f"{Width}x{Height}+{Left}+{Top}")

    def _SchedulePreview(self, *Arguments):
        if self.PreviewTimer is not None:
            self.Root.after_cancel(self.PreviewTimer)
        self.PreviewTimer = self.Root.after(200, self._PreviewImage)

    def _PreviewImage(self):
        self.PreviewTimer = None
        self.ImageValid = False
        self.Capacity.set(f"{MEMORY_TYPES[self.Variables['memory'].get()][0] // 1024} KB")
        for Key, Field in self.ImageFields.items():
            Field.set("Not loaded" if Key == "format" else "-")
        Filename = self.Variables["file"].get()
        if Filename:
            try:
                Format, Memory = LoadImage(Filename, self.Variables["address"].get(), self.Variables["memory"].get())
                self.ImageFields["format"].set(Format)
                self.ImageFields["size"].set(f"{len(Memory)} bytes")
                self.ImageFields["span"].set(f"0x{min(Memory):04X} - 0x{max(Memory):04X}")
                self.ImageFields["checksum"].set(f"0x{sum(Memory.values()) & 0xFFFF:04X}")
                self.ImageValid = True
                self.Status.set("Image loaded. Ready to program.")
            except (OSError, ValueError) as Error:
                self.ImageFields["format"].set("Invalid image")
                self.Status.set(f"Load error: {Error}")
        self._UpdateControls()

    def _RenderTerminal(self):
        self.Output.configure(state="normal")
        self.Output.delete("1.0", "end")
        for Line in self.Lines:
            Match = re.match(r"^(\d{2}:\d{2}:\d{2}\.\d{3}) (TX|RX) (\[\d+\]) (.*?)  (.*)$", Line)
            if Match:
                Stamp, Direction, Length, Hex, Payload = Match.groups()
                self.Output.insert("end", Stamp, ("timestamp",))
                self.Output.insert("end", f" {Direction} ", ("direction",))
                self.Output.insert("end", Length + " ")
                self.Output.insert("end", Hex, ("hex",))
                self.Output.insert("end", "  " + Payload, ("command" if Direction == "TX" and Payload.startswith(":") else "payload",))
            else:
                self.Output.insert("end", Line, ("error",) if Line.startswith("ERROR:") else ())
            self.Output.insert("end", "\n")
        self.Output.configure(state="disabled")
        self.Output.see("end")

    def _Options(self):
        return {Key: Variable.get() for Key, Variable in self.Variables.items()}

    def _Browse(self):
        Filename = filedialog.askopenfilename(parent=self.Root, filetypes=[
            ("EPROM images", "*.bin *.rom *.img *.hex *.ihx"), ("All files", "*.*")])
        if Filename:
            self.Variables["file"].set(Filename)

    def _RefreshPorts(self):
        try:
            from serial.tools.list_ports import comports

            Ports = [Port.device for Port in comports()]
            self.PortCombo.configure(values=Ports)
            if not self.Variables["port"].get() and Ports:
                self.Variables["port"].set(Ports[0])
        except ImportError:
            self.Status.set("Missing pyserial")
            messagebox.showerror("Missing dependency", "Install pyserial for this Python installation:\npython -m pip install pyserial", parent=self.Root)

    def _Start(self, Operation, Value=None):
        if self.Busy:
            return
        self.Busy = True
        self.Status.set("Working...")
        self._UpdateControls()
        self.Session.Submit(Operation, Value)

    def _Connect(self):
        if self.ConnectedPort is not None:
            self._Start("disconnect")
        elif self.Variables["port"].get():
            self._Start("connect", self.Variables["port"].get())
        else:
            messagebox.showerror("Connection", "Select a serial port", parent=self.Root)

    def _Program(self):
        Options = self._Options()
        try:
            if not Options["port"]:
                raise ValueError("Select a serial port")
            LoadImage(Options["file"], Options["address"], Options["memory"])
        except (OSError, ValueError) as Error:
            messagebox.showerror("Image", str(Error), parent=self.Root)
            return
        self.Progress["value"] = 0
        self.Result.set("Programming...")
        self._Start("program", Options)

    def _UpdateControls(self):
        for Widget in self.Inputs + [self.ConnectButton, self.ProgramButton]:
            Widget.configure(state="disabled" if self.Busy else "normal")
        self.ProgramButton.configure(state="normal" if self.ImageValid and self.Busy == False else "disabled")
        self.MemoryCombo.configure(state="disabled" if self.Busy else "readonly")
        self.PortCombo.configure(state="disabled" if self.Busy or self.ConnectedPort else "readonly")
        self.ConnectButton.configure(text="Disconnect" if self.ConnectedPort else "Connect")
        for Button in self.CommandButtons:
            Button.configure(state="normal" if self.ConnectedPort and not self.Busy else "disabled")

    def _Poll(self):
        Changed = False
        for Index in range(200):
            try:
                Event, Value = self.Session.Events.get_nowait()
            except queue.Empty:
                break
            if Event == "log":
                self.Lines.append(Value)
                Changed = True
            elif Event == "connected":
                self.ConnectedPort = Value
            elif Event == "progress":
                self.Progress["value"] = Value
                self.Result.set(f"Transferred {Value:.0f}%")
            elif Event == "error":
                if self.Result.get() == "Programming..." or self.Result.get().startswith("Transferred"):
                    self.Result.set("Failed - see terminal")
                messagebox.showerror("NG emulator", Value, parent=self.Root)
            elif Event == "done":
                if self.Result.get() == "Transferred 100%":
                    self.Result.set("Completed - emulation enabled")
                self.Busy = False
                self.Status.set(f"Connected: {self.ConnectedPort}" if self.ConnectedPort else "Disconnected")
                self._UpdateControls()
        if Changed:
            self._RenderTerminal()
        self.Root.after(50, self._Poll)

    def _ClearTerminal(self):
        self.Lines.clear()
        self.Output.configure(state="normal")
        self.Output.delete("1.0", "end")
        self.Output.configure(state="disabled")

    def _SaveLog(self):
        Filename = filedialog.asksaveasfilename(parent=self.Root, defaultextension=".txt")
        if Filename:
            try:
                Path(Filename).write_text("\n".join(self.Lines) + "\n", encoding="utf-8")
            except OSError as Error:
                messagebox.showerror("Save log", str(Error), parent=self.Root)

    def _Close(self):
        if self.Busy and not messagebox.askyesno("Close", "Cancel the current operation and close?", parent=self.Root):
            return
        try:
            self.SettingsPath.write_text(json.dumps(self._Options()), encoding="utf-8")
        except OSError:
            pass
        self.Session.Close()
        self.Root.destroy()


def Main():
    if platform.system() == "Windows":
        # Lets the taskbar show the EPROM icon instead of the Python interpreter icon.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EPROM.EMU.NG.GUI")
    Root = tk.Tk()
    NGApplication(Root)
    Root.mainloop()


if __name__ == "__main__":
    Main()