from enum import StrEnum

class RiskCategory(StrEnum):
    """
    Risk category defining one of multiple risk types which the system can detect.
    These risk categories have the following values:

    DoS - DoS (Denial of Service) allows attackers to disrupt or crash a service or system.
    Usually is a consequence of poor resource management or excessive memory allocation.

    Mem. Corr. - Memory Corruption allows attackers to alter data in memory or trigger unexpected behavior.
    Usually is a consequence of unsafe memory management and improper validation.

    Priv - Privilege Escalation allows attackers to gain higher access rights than originally intended.
    Usually is a consequence of flawed authorization and weak access controls.

    Exec Code - Remote Code Execution allows attackers to execute arbitrary commands or code on the host system.
    Usually is a consequence of using non-sanitized inputs passed directly to the shell or execution environment.

    Overflow - Buffer Overflow allows attackers to execute arbitrary code or cause a crash by writing more data to a buffer than it can hold.
    Usually is a consequence of a lack of bounds checking.

    Info - Information Exposure allows attackers to gain access to sensitive or restricted data.
    Usually is a consequence of improper error handling, stack/memory leakage, or insufficient data hiding.

    Safe - Safe indicates a category free of vulnerabilities or successfully patched code.
    Usually is a consequence of proper neutralization and adherence to secure coding practices.
    """
    DoS = "DoS"
    MemCorr ="Mem. Corr."
    Priv ="+Priv"
    ExecCode="Exec Code"
    Overflow="Overflow"
    Info="+Info"
    Safe="Safe"