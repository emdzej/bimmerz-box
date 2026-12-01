"""Bimmerz Box: the board's parts and nets, one place for the schematic
(gen_sch.py) and the board (gen_pcb.py).

docs/hardware.md is the spec. This board carries the Waveshare ESP32-P4-WIFI6-DB
(ESP32-P4NRW32X + ESP32-C5 radio, TF slot, USB-C) on two 1x20 female headers, and
around it the car side:
- power: OBD pin 16 → F1 polyfuse → D1 reverse battery → VBAT, D2 TVS, an AP63205 5 V buck
  into the module's VSYS (its own MP1658 makes 3V3, 3 A, which feeds the logic here). R1/R2 on
  the buck's EN: an undervoltage cut-off (the spec's comparator).
- K-line: one L9637D (510 Ω tester pull-up, 1 nF), switched to OBD pin 7 and pin 8 by two
  CPC1017N PhotoMOS relays (60 V; the spec's TMUX1208 is a 5.5 V switch and can't). Pin 8's relay
  is driven by K8_EN AND NOT DOIP_ACT (U9, U10): it can't close while DoIP puts 12 V on pin 8.
- DoIP activation: Q1 AO3401 high side, gate from Q2, 510 Ω to OBD pin 8.
- L-line: Q3 2N7002 pulls OBD pin 15 low.
- CAN: TJA1051T/3, L2 common-mode choke, D4 NUP2105L, to OBD 6/14. S tied low (always on).
- Ethernet (DoIP): W5500 on SPI (the P4's RMII pins TXD0/TXD1 are GPIO34/35 or 41/42, none on
  the module's headers), H1102NL transformer to OBD 3/11/12/13, as WIZnet's W5500-Ref-ExternalMag.
- I-Bus: TH3122 (Melexis' application circuit), TxD through U12 74AHCT1G125 (its input reads
  3.3 V; the TH3122 wants 0.75·VCC), RxD and SEN/STA through dividers; to J3, a 3-pin JST-PH
  (bus, GND, +12 V in through F2/D3).
- VBAT sense to an ADC pin; PWR/WIFI/COMM/FAULT LEDs; RESET (the module's RUN) and MULTI buttons.

Board coordinates: x right, y down, mm; the plug's pin 1 at (0, 0). Each part: ref, lib_id, value,
footprint, {pin: net}, (x, y, rotation, side). Pins not listed are not connected.
"""

R = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
C = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
def r(v): return ("Device:R", v, R)
def c(v): return ("Device:C", v, C)
LED = "LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"

BOARD = (-6.65, -83.0, 34.65, 2.25)  # x0, y0, x1, y1
# the module: centre at (14, -47), USB-C end at the back (y -82), the antenna end toward the plug
# (its overhang ends at y -6.1): no copper under the antenna
MODULE = (14.0, -47.0)
ANTENNA_KEEPOUT = (6.5, -14.5, 21.5, -5.8)  # to y -5.8: the antenna ends at -6.1; OBD 12/13 need the channel  # the antenna is 13 mm wide, x 7.5..20.5

# GPIOs (module pins): see docs; GPIO7/8 are the module's I2C (codec, 2.2k pull-ups), GPIO24/25
# its USB header, so unused here
MOD = {
    "3": "GND", "8": "GND", "13": "GND", "18": "GND", "23": "GND", "28": "GND", "33": "GND", "38": "GND",
    "36": "3V3", "39": "5V", "30": "RUN",
    # left column (pins 1-20, back to front)
    "15": "ETH_SCLK", "14": "ETH_MOSI", "12": "ETH_MISO", "11": "ETH_CS", "10": "ETH_INT",
    "9": "IBUS_TX", "7": "IBUS_RX", "6": "IBUS_EN", "5": "IBUS_SEN",
    "4": "LED_WIFI", "2": "LED_COMM",
    # right column (pins 21-40, front to back)
    "21": "KTX", "22": "KRX", "24": "K7_EN", "25": "K8_EN", "26": "DOIP_ACT", "27": "LLINE_DRV",
    "1": "CAN_TX", "31": "CAN_RX", "32": "MULTI", "34": "LED_FAULT", "35": "VBAT_SENSE",
}

PARTS = [
    # ---- the plug, power
    ("J1", "navx:OBD-II_Plug", "C-OBD-II-16M", "navx:COMTECH_C-OBD-II-16M",
     {"3": "ETX_P", "4": "GND", "5": "GND", "6": "CANH_OBD", "7": "K7", "8": "K8", "11": "ETX_N", "12": "ERX_P",
      "13": "ERX_N", "14": "CANL_OBD", "15": "LLINE", "16": "VBAT_IN"}, (0, 0, 0, "F")),
    ("F1", "Device:Polyfuse", "750mA 33V (1812L075/33)", "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder",
     {"1": "VBAT_IN", "2": "VBAT_F"}, (31.6, -6.0, 90, "B")),
    ("D1", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA_Handsoldering", {"1": "VBAT", "2": "VBAT_F"}, (31.6, -14.0, 270, "B")),
    ("D2", "Device:D_TVS", "SMBJ20A", "Diode_SMD:D_SMB_Handsoldering", {"1": "VBAT", "2": "GND"}, (26.9, -10.0, 90, "B")),
    ("C1", "Device:C", "10uF 50V", "Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder", {"1": "VBAT", "2": "GND"}, (26.4, -17.8, 90, "B")),
    ("C2", "Device:C", "10uF 50V", "Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder", {"1": "VBAT", "2": "GND"}, (31.1, -20.2, 0, "B")),
    ("U1", "Regulator_Switching:AP63205WU", "AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6_HandSoldering",
     {"1": "5V", "2": "EN_UV", "3": "VBAT", "4": "GND", "5": "SW", "6": "BST"}, (31.1, -23.6, 0, "B")),
    ("R1", *r("100k"), {"1": "VBAT", "2": "EN_UV"}, (25.1, -28.6, 90, "B")),
    ("R2", *r("21k 1%"), {"1": "EN_UV", "2": "GND"}, (27.3, -28.6, 90, "B")),
    ("C3", *c("100nF"), {"1": "SW", "2": "BST"}, (27.1, -24.1, 90, "B")),
    ("L1", "Device:L", "4.7uH (SRN4018-4R7M)", "Inductor_SMD:L_Bourns-SRN4018",
     {"1": "SW", "2": "5V"}, (31.1, -28.6, 180, "B")),
    ("C4", "Device:C", "22uF 16V", "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder", {"1": "5V", "2": "GND"}, (29.6, -36.6, 0, "B")),
    ("C35", "Device:C", "22uF 16V", "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder", {"1": "5V", "2": "GND"}, (29.6, -39.6, 0, "B")),
    ("R3", *r("100k"), {"1": "VBAT", "2": "VBAT_SENSE"}, (25.6, -43.3, 90, "B")),
    ("R4", *r("22k 1%"), {"1": "VBAT_SENSE", "2": "GND"}, (27.8, -43.3, 90, "B")),
    ("C5", *c("100nF"), {"1": "VBAT_SENSE", "2": "GND"}, (30.0, -43.3, 90, "B")),

    # ---- the module
    ("U2", "navx:ESP32-P4-WIFI6-DB", "ESP32-P4-WIFI6-DB-M", "navx:Waveshare_ESP32-P4-WIFI6-DB_Socket", MOD, (MODULE[0], MODULE[1], 0, "F")),

    # ---- K-line
    ("U3", "navx:L9637D", "L9637D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "KRX", "3": "3V3", "4": "KTX", "5": "GND", "6": "KBUS", "7": "VBAT"}, (29.6, -49.6, 0, "B")),
    ("R5", "Device:R", "510 1210", "Resistor_SMD:R_1210_3225Metric_Pad1.30x2.65mm_HandSolder", {"1": "KBUS", "2": "VBAT"}, (32.5, -55.6, 90, "B")),
    ("C6", *c("1nF 50V"), {"1": "KBUS", "2": "GND"}, (29.8, -55.4, 90, "B")),
    ("C7", *c("100nF"), {"1": "3V3", "2": "GND"}, (25.4, -55.4, 90, "B")),
    ("C8", *c("100nF 50V"), {"1": "VBAT", "2": "GND"}, (27.6, -55.4, 90, "B")),
    ("K1", "Relay_SolidState:CPC1017N", "CPC1017N", "Package_SO:SOP-4_3.8x4.1mm_P2.54mm",
     {"1": "K7_LED", "2": "GND", "3": "KBUS", "4": "K7"}, (30.3, -8.2, 0, "F")),
    ("K2", "Relay_SolidState:CPC1017N", "CPC1017N", "Package_SO:SOP-4_3.8x4.1mm_P2.54mm",
     {"1": "K8_LED", "2": "GND", "3": "KBUS", "4": "K8"}, (30.3, -13.4, 0, "F")),
    ("R6", *r("470"), {"1": "K7_EN", "2": "K7_LED"}, (25.4, -8.2, 90, "F")),
    ("R7", *r("470"), {"1": "K8_DRV", "2": "K8_LED"}, (25.4, -13.4, 90, "F")),
    ("U9", "74xGxx:74LVC1G04", "74LVC1G04", SOT235, {"2": "DOIP_ACT", "3": "GND", "4": "DOIP_N", "5": "3V3"}, (29.9, -18.6, 0, "F")),
    ("U10", "74xGxx:74LVC1G08", "74LVC1G08", SOT235, {"1": "K8_EN", "2": "DOIP_N", "3": "GND", "4": "K8_DRV", "5": "3V3"}, (29.9, -23.0, 0, "F")),
    ("C9", *c("100nF"), {"1": "3V3", "2": "GND"}, (33.15, -18.6, 90, "F")),
    ("C10", *c("100nF"), {"1": "3V3", "2": "GND"}, (33.15, -23.0, 90, "F")),
    ("R8", *r("100k"), {"1": "K8_EN", "2": "GND"}, (25.4, -23.0, 90, "F")),
    ("R9", *r("100k"), {"1": "K7_EN", "2": "GND"}, (25.4, -18.6, 90, "F")),

    # ---- DoIP activation (12 V through 510 Ω on OBD pin 8) and the L-line
    ("Q1", "Transistor_FET:AO3401A", "AO3401A", SOT23, {"1": "DOIP_G", "2": "VBAT", "3": "DOIP_HV"}, (29.9, -27.4, 0, "F")),
    ("R10", *r("10k"), {"1": "VBAT", "2": "DOIP_G"}, (33.15, -27.4, 90, "F")),
    ("R11", *r("33k"), {"1": "DOIP_G", "2": "DOIP_PD"}, (25.4, -27.4, 90, "F")),
    ("Q2", "Transistor_FET:2N7002", "2N7002", SOT23, {"1": "DOIP_ACT", "2": "GND", "3": "DOIP_PD"}, (29.9, -31.8, 0, "F")),
    ("R12", *r("100k"), {"1": "DOIP_ACT", "2": "GND"}, (25.4, -31.8, 90, "F")),
    ("R13", "Device:R", "510 1210", "Resistor_SMD:R_1210_3225Metric_Pad1.30x2.65mm_HandSolder", {"1": "DOIP_HV", "2": "K8"}, (30.0, -36.3, 0, "F")),
    ("Q3", "Transistor_FET:2N7002", "2N7002", SOT23, {"1": "LLINE_DRV", "2": "GND", "3": "LLINE_Q"}, (29.9, -40.6, 0, "F")),
    ("R35", "Device:R", "100 1206", "Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder", {"1": "LLINE_Q", "2": "LLINE"}, (29.9, -44.0, 0, "F")),  # limits Q3 if pin 15 sits at 12 V
    ("R14", *r("100k"), {"1": "LLINE_DRV", "2": "GND"}, (25.4, -40.6, 90, "F")),

    # ---- CAN
    ("U4", "Interface_CAN_LIN:TJA1051T-3", "TJA1051T/3", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "CAN_TX", "2": "GND", "3": "5V", "4": "CAN_RX", "5": "3V3", "6": "CANL", "7": "CANH", "8": "GND"}, (11.0, -18.5, 0, "B")),
    ("L2", "Filter:Choke_CommonMode_FerriteCore_1234", "744232102 (WE-SL2)", "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2",
     {"1": "CANH", "4": "CANH_OBD", "2": "CANL", "3": "CANL_OBD"}, (12.0, -25.0, 180, "B")),
    ("D4", "Power_Protection:NUP2105L", "NUP2105L", SOT23, {"1": "CANH_OBD", "2": "CANL_OBD", "3": "GND"}, (19.3, -25.0, 0, "B")),
    ("C11", *c("100nF"), {"1": "5V", "2": "GND"}, (17.5, -16.8, 0, "B")),
    ("C12", *c("100nF"), {"1": "3V3", "2": "GND"}, (17.5, -19.6, 0, "B")),

    # ---- Ethernet: W5500 and the H1102NL to OBD 3/11/12/13 (WIZnet W5500-Ref-ExternalMag)
    ("U5", "Interface_Ethernet:W5500", "W5500", "Package_QFP:LQFP-48_7x7mm_P0.5mm",
     {"1": "TXN", "2": "TXP", "3": "GND", "4": "3V3A", "5": "RXN", "6": "RXP", "8": "3V3A", "9": "GND", "10": "EXRES1",
      "11": "3V3A", "14": "GND", "15": "3V3A", "16": "GND", "17": "3V3A", "19": "GND", "20": "TOCAP", "21": "3V3A",
      "22": "1V2O", "28": "3V3", "29": "GND", "30": "XI", "31": "XO", "32": "ETH_CS", "33": "ETH_SCLK", "34": "ETH_MISO",
      "35": "ETH_MOSI", "36": "ETH_INT", "37": "ETH_RST", "48": "GND",
      "23": "GND", "38": "GND", "39": "GND", "40": "GND", "41": "GND", "42": "GND"}, (14.0, -38.0, 180, "B")),
    ("T1", "navx:H1102NL", "H1102NL", "Transformer_SMD:Transformer_Ethernet_CNDtek_H1102N",
     {"1": "TXP", "2": "TXCT", "3": "TXN", "6": "RDP", "7": "RXBIAS", "8": "RDN", "9": "ERX_N", "10": "BS3",
      "11": "ERX_P", "14": "ETX_N", "15": "BS4", "16": "ETX_P"}, (-0.4, -12.5, 180, "B")),
    ("R15", *r("49.9 1%"), {"1": "3V3A", "2": "TXP"}, (-5.0, -31.0, 90, "B")),
    ("R16", *r("49.9 1%"), {"1": "3V3A", "2": "TXN"}, (-2.8, -31.0, 90, "B")),
    ("R17", *r("10"), {"1": "3V3A", "2": "TXCT"}, (-0.6, -31.0, 90, "B")),
    ("C13", *c("22nF"), {"1": "TXCT", "2": "GND"}, (1.6, -31.0, 90, "B")),
    ("C14", *c("6.8nF"), {"1": "RXP", "2": "RDP"}, (-5.0, -35.4, 90, "B")),
    ("C15", *c("6.8nF"), {"1": "RXN", "2": "RDN"}, (-2.8, -35.4, 90, "B")),
    ("R18", *r("82 1%"), {"1": "RXP", "2": "RXBIAS"}, (-0.6, -35.4, 90, "B")),
    ("R19", *r("82 1%"), {"1": "RXN", "2": "RXBIAS"}, (1.6, -35.4, 90, "B")),
    ("C16", *c("10nF"), {"1": "RXBIAS", "2": "GND"}, (-5.0, -39.8, 90, "B")),
    ("R20", *r("75 1%"), {"1": "BS3", "2": "BS"}, (-4.9, -22.9, 90, "B")),
    ("R21", *r("75 1%"), {"1": "BS4", "2": "BS"}, (-2.6, -22.9, 90, "B")),
    ("C17", "Device:C", "4.7nF 2kV", "Capacitor_SMD:C_1808_4520Metric", {"1": "BS", "2": "GND"}, (-0.8, -26.5, 0, "B")),
    ("R22", *r("12.4k 1%"), {"1": "EXRES1", "2": "GND"}, (7.7, -42.2, 90, "B")),
    ("C18", *c("10nF"), {"1": "1V2O", "2": "GND"}, (14.2, -46.2, 90, "B")),
    ("C19", *c("4.7uF"), {"1": "TOCAP", "2": "GND"}, (12.0, -46.2, 90, "B")),
    ("FB1", "Device:FerriteBead", "120R@100MHz 0603", "Inductor_SMD:L_0603_1608Metric", {"1": "3V3", "2": "3V3A"}, (9.5, -30.6, 0, "B")),
    ("C20", *c("10uF"), {"1": "3V3A", "2": "GND"}, (13.4, -30.6, 0, "B")),
    ("C21", *c("100nF"), {"1": "3V3A", "2": "GND"}, (7.7, -34.4, 90, "B")),
    ("C22", *c("100nF"), {"1": "3V3A", "2": "GND"}, (7.7, -38.2, 90, "B")),
    ("C23", *c("100nF"), {"1": "3V3A", "2": "GND"}, (20.3, -34.4, 90, "B")),
    ("C24", *c("100nF"), {"1": "3V3", "2": "GND"}, (20.3, -38.2, 90, "B")),
    ("C25", *c("10uF"), {"1": "3V3", "2": "GND"}, (17.6, -30.6, 0, "B")),
    ("Y1", "Device:Crystal_GND24", "25MHz 20ppm 18pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm_HandSoldering",
     {"1": "XI", "2": "GND", "3": "XO", "4": "GND"}, (18.1, -46.6, 0, "B")),
    ("C26", *c("18pF"), {"1": "XI", "2": "GND"}, (15.9, -51.0, 90, "B")),
    ("C27", *c("18pF"), {"1": "XO", "2": "GND"}, (20.1, -51.0, 90, "B")),
    ("R23", *r("1M"), {"1": "XI", "2": "XO"}, (18.0, -54.1, 0, "B")),
    ("R24", *r("10k"), {"1": "3V3", "2": "ETH_RST"}, (20.3, -42.2, 90, "B")),
    ("C28", *c("1uF"), {"1": "ETH_RST", "2": "GND"}, (9.9, -46.2, 90, "B")),

    # ---- I-Bus: TH3122 as Melexis' application circuit, to J3
    ("U6", "navx:TH3122", "TH3122.4 KDF", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
     {"1": "IBUS_VS", "2": "IBUS_EN", "3": "IB5V", "4": "GND", "5": "GND", "6": "IBUS_PIN", "7": "GND",
      "9": "IB_SEN5", "10": "IB_RX5", "11": "IB_TX5", "12": "GND", "13": "GND", "16": "IB5V"}, (14.0, -62.0, 0, "F")),
    ("D5", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"1": "IBUS_VS", "2": "VBAT"}, (8.0, -53.3, 90, "F")),
    ("C29", "Device:C", "10uF 50V", "Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder", {"1": "IBUS_VS", "2": "GND"}, (11.0, -53.3, 90, "F")),
    ("C30", *c("47nF 50V"), {"1": "IBUS_VS", "2": "GND"}, (14.4, -53.3, 90, "F")),
    ("C31", *c("10uF"), {"1": "IB5V", "2": "GND"}, (16.8, -53.3, 90, "F")),
    ("C32", *c("82pF 50V"), {"1": "IBUS_PIN", "2": "GND"}, (8.0, -70.0, 90, "F")),
    ("L3", "Device:L", "33uH 1210", "Inductor_SMD:L_1210_3225Metric_Pad1.42x2.65mm_HandSolder", {"1": "IBUS_PIN", "2": "IBUS"}, (11.2, -70.3, 90, "F")),
    ("C33", *c("100pF 50V"), {"1": "IBUS", "2": "GND"}, (14.4, -70.0, 90, "F")),
    ("U12", "74xGxx:74AHCT1G125", "74AHCT1G125", SOT235, {"1": "GND", "2": "IBUS_TX", "3": "GND", "4": "IB_TX5", "5": "IB5V"}, (10.0, -75.5, 0, "F")),
    ("C34", *c("100nF"), {"1": "IB5V", "2": "GND"}, (14.0, -75.5, 90, "F")),
    ("R25", *r("10k"), {"1": "IB_RX5", "2": "IBUS_RX"}, (16.4, -75.5, 90, "F")),
    ("R26", *r("20k"), {"1": "IBUS_RX", "2": "GND"}, (18.8, -75.5, 90, "F")),
    ("R27", *r("10k"), {"1": "IB_SEN5", "2": "IBUS_SEN"}, (16.8, -70.0, 90, "F")),
    ("R28", *r("20k"), {"1": "IBUS_SEN", "2": "GND"}, (19.2, -70.0, 90, "F")),
    ("R29", *r("100k"), {"1": "IBUS_EN", "2": "GND"}, (19.2, -53.3, 90, "F")),
    ("R34", *r("100k"), {"1": "3V3", "2": "IBUS_TX"}, (10.0, -78.6, 0, "F")),  # TxD recessive while the P4 is in reset or boot
    ("J3", "Connector_Generic:Conn_01x03", "I-Bus (JST-PH)", "Connector_JST:JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal",
     {"1": "IBUS", "2": "GND", "3": "IBUS_12V"}, (-3.0, -66.0, 270, "F")),
    ("F2", "Device:Polyfuse", "500mA 30V (1812L050/30)", "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder", {"1": "IBUS_12V", "2": "IBUS_12F"}, (-4.3, -55.0, 90, "F")),
    ("D3", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA_Handsoldering", {"1": "VBAT", "2": "IBUS_12F"}, (0.5, -51.0, 90, "F")),

    # ---- LEDs and buttons
    ("D6", "Device:LED", "green", LED, {"1": "GND", "2": "LED_PWR_A"}, (-3.5, -78.0, 0, "F")),
    ("R30", *r("2.2k"), {"1": "3V3", "2": "LED_PWR_A"}, (-3.5, -75.5, 0, "F")),
    ("D7", "Device:LED", "blue", LED, {"1": "GND", "2": "LED_WIFI_A"}, (-3.5, -45.0, 0, "F")),
    ("R31", *r("1k"), {"1": "LED_WIFI", "2": "LED_WIFI_A"}, (-3.5, -42.5, 0, "F")),
    ("D8", "Device:LED", "amber", LED, {"1": "GND", "2": "LED_COMM_A"}, (-3.5, -38.0, 0, "F")),
    ("R32", *r("1k"), {"1": "LED_COMM", "2": "LED_COMM_A"}, (-3.5, -35.5, 0, "F")),
    ("D9", "Device:LED", "red", LED, {"1": "GND", "2": "LED_FAULT_A"}, (31.5, -70.0, 0, "F")),
    ("R33", *r("1k"), {"1": "LED_FAULT", "2": "LED_FAULT_A"}, (31.5, -67.5, 0, "F")),
    ("SW1", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_PTS810", {"1": "RUN", "2": "GND"}, (30.5, -78.0, 0, "F")),
    ("SW2", "Switch:SW_Push", "MULTI", "Button_Switch_SMD:SW_SPST_PTS810", {"1": "MULTI", "2": "GND"}, (30.5, -59.0, 0, "F")),
]

POWER_FLAGS = ["VBAT_IN", "GND", "VBAT", "5V", "3V3A", "IBUS_12V", "IBUS_VS"]

# wider tracks for the supply and the buses (mm)
NETCLASSES = {
    "Power": (0.4, ["VBAT_IN", "VBAT_F", "VBAT", "5V", "SW", "IBUS_12V", "IBUS_12F"]),  # not GND: a plane net, 0.25 mm stubs into the W5500's 0.5 mm pitch
    "Bus": (0.3, ["KBUS", "K7", "K8", "3V3", "3V3A", "LLINE", "DOIP_HV", "IBUS", "IBUS_PIN", "IBUS_VS", "IB5V"]),
}
