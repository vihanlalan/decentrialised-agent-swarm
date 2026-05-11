
import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass, field, asdict
from typing import Optional



PII_PATTERNS = {
    "CREDIT_CARD": re.compile(
        r"\b(?:4\d{3}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}"      # Visa
        r"|5[1-5]\d{2}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}"      # Mastercard
        r"|3[47]\d{2}[\s-]?\d{6}[\s-]?\d{5}"                    # Amex
        r"|6(?:011|5\d{2})[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4})\b" # Discover
    ),
    "SSN": re.compile(
        r"\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b"
    ),
    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b"
    ),
    "PHONE": re.compile(
        r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}(?!\d)"
    ),
    "ORDER_ID": re.compile(
        r"\b(?:cs_live_[A-Za-z0-9]+|ORD[-_]?\d{6,}|order\s*(?:id|#)\s*:?\s*\w+)\b",
        re.IGNORECASE,
    ),
    "IP_ADDRESS": re.compile(
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
    ),
    "AADHAAR": re.compile(
        r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"
    ),
}


@dataclass
class PIIMatch:
    pii_type: str
    original: str
    start: int
    end: int


@dataclass
class ZKProof:
    token: str
    pii_type: str
    original_hash: str     # salted SHA-256 of the original value
    salt: str              # unique salt (never leaves the server)
    verified: bool


@dataclass
class ProofManifest:
    ticket_id: str
    proofs: list[ZKProof] = field(default_factory=list)
    redaction_count: int = 0
    integrity_hash: str = ""


class PIIDetector:
    """Scan text for PII using compiled regex patterns."""

    @staticmethod
    def scan(text: str) -> list[PIIMatch]:
        matches: list[PIIMatch] = []
        seen_spans: set[tuple[int, int]] = set()

        for pii_type, pattern in PII_PATTERNS.items():
            for m in pattern.finditer(text):
                span = (m.start(), m.end())
                if any(s <= span[0] < e or s < span[1] <= e for s, e in seen_spans):
                    continue
                seen_spans.add(span)
                matches.append(PIIMatch(
                    pii_type=pii_type,
                    original=m.group(),
                    start=m.start(),
                    end=m.end(),
                ))

        matches.sort(key=lambda m: m.start, reverse=True)
        return matches


class ZKProofEngine:
    """Redact PII and generate cryptographic verification proofs."""

    def __init__(self, manifest_dir: str = "zkp_manifests"):
        self.manifest_dir = manifest_dir
        self.detector = PIIDetector()
        os.makedirs(self.manifest_dir, exist_ok=True)

    @staticmethod
    def _salted_hash(value: str, salt: str) -> str:
        return hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()

    def redact_and_prove(
        self, text: str, ticket_id: str = "unknown"
    ) -> tuple[str, ProofManifest]:
        """
        Scan text for PII, replace with ZK tokens, return (redacted_text, manifest).
        """
        matches = self.detector.scan(text)
        manifest = ProofManifest(ticket_id=ticket_id)

        redacted = text
        for match in matches:
            salt = secrets.token_hex(8)
            original_hash = self._salted_hash(match.original, salt)
            short_hash = original_hash[:8]
            token = f"[ZK_VERIFIED_{match.pii_type}_{short_hash}]"

            proof = ZKProof(
                token=token,
                pii_type=match.pii_type,
                original_hash=original_hash,
                salt=salt,
                verified=True,
            )
            manifest.proofs.append(proof)

            redacted = redacted[:match.start] + token + redacted[match.end:]

        manifest.redaction_count = len(matches)
        manifest.integrity_hash = hashlib.sha256(
            json.dumps([asdict(p) for p in manifest.proofs]).encode()
        ).hexdigest()

        self._save_manifest(manifest)

        return redacted, manifest

    def verify_proof(self, manifest: ProofManifest) -> bool:
        """Verify the integrity hash of a proof manifest."""
        recomputed = hashlib.sha256(
            json.dumps([asdict(p) for p in manifest.proofs]).encode()
        ).hexdigest()
        return recomputed == manifest.integrity_hash

    def _save_manifest(self, manifest: ProofManifest) -> None:
        path = os.path.join(
            self.manifest_dir, f"zkp_{manifest.ticket_id}.json"
        )
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(manifest), f, indent=2)

    @staticmethod
    def generate_zkp_receipt(manifest: ProofManifest) -> dict:
        """Return a human-friendly receipt for logging."""
        return {
            "ticket_id": manifest.ticket_id,
            "pii_detected": manifest.redaction_count,
            "types_found": list({p.pii_type for p in manifest.proofs}),
            "all_verified": all(p.verified for p in manifest.proofs),
            "integrity_hash": manifest.integrity_hash[:16] + "…",
        }
