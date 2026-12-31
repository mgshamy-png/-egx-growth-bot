# EGX Smart Trader - Stock Universe

BASE_STOCKS = [
    "COMI.CA", "HRHO.CA", "ETEL.CA", "EFIH.CA",
    "FWRY.CA", "SWDY.CA", "ABUK.CA", "MFPC.CA",
    "ORAS.CA", "PHDC.CA", "TMGH.CA", "ISPH.CA",
    "CLHO.CA", "SKPC.CA", "EGAL.CA", "JUFO.CA",
    "AUTO.CA", "ORWE.CA", "ADIB.CA", "SAUD.CA"
]

EGX70_STOCKS = [
    "OCDI.CA", "MASR.CA", "ELKA.CA", "EHDR.CA",
    "ELSH.CA", "ZMID.CA", "EIUD.CA", "IDRE.CA",
    "OBRI.CA", "ARAB.CA", "PRDC.CA", "BONY.CA",
    "AMIA.CA", "AMER.CA", "EGTS.CA", "SDTI.CA",
    "UEGC.CA", "NCCW.CA", "ENGC.CA", "DAPH.CA",
    "IEEC.CA", "ARCC.CA", "MBSC.CA", "SVCE.CA",
    "SCEM.CA", "LCSW.CA", "PRCL.CA", "ATQA.CA",
    "ISMQ.CA", "ASCM.CA", "ELEC.CA", "EGCH.CA",
    "ICFC.CA", "GDWA.CA", "UNIP.CA", "PHAR.CA",
    "MPCI.CA", "NIPH.CA", "SIPC.CA", "MCRO.CA",
    "MEPA.CA", "GOUR.CA", "MPCO.CA", "POUL.CA",
    "ISMA.CA", "COSG.CA", "ZEOT.CA", "AIFI.CA",
    "ORWE.CA", "KABO.CA", "DSCW.CA", "HDBK.CA",
    "CIEB.CA", "EXPA.CA", "CNFN.CA", "OFH.CA",
    "ASPI.CA", "ACTF.CA", "VALU.CA", "ATLC.CA",
    "AIHC.CA", "AIDC.CA", "OIH.CA", "MPRC.CA",
    "MOED.CA", "TAQA.CA", "ETRS.CA", "CSAG.CA",
    "MTIE.CA"
]

# Combine lists and remove duplicates
STOCKS = list(dict.fromkeys(BASE_STOCKS + EGX70_STOCKS))
VALID_STOCKS = [
    symbol for symbol in STOCKS
    if symbol not in [
        "AUTO.CA",
        "EIUD.CA",
        "BONY.CA",
        "GOUR.CA",
        "ACTF.CA",
        "VALU.CA",
        "AIHC.CA",
        "AIDC.CA",
        "TAQA.CA"
    ]
]
print("AVAILABLE STOCKS:", len(VALID_STOCKS))
print("TOTAL UNIQUE STOCKS:", len(STOCKS))