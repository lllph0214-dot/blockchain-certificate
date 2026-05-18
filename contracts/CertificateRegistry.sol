// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract CertificateRegistry {
    struct Certificate {
        string certificateId;
        bytes32 certificateHash;
        string issuer;
        uint256 issuedAt;
        bool exists;
    }

    address public owner;
    mapping(string => Certificate) private certificates;
    mapping(bytes32 => bool) private usedHashes;

    event CertificateRegistered(
        string certificateId,
        bytes32 certificateHash,
        string issuer,
        uint256 issuedAt
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can register certificates");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function registerCertificate(
        string calldata certificateId,
        bytes32 certificateHash,
        string calldata issuer
    ) external onlyOwner {
        require(!certificates[certificateId].exists, "Certificate ID already exists");
        require(!usedHashes[certificateHash], "Certificate hash already exists");

        certificates[certificateId] = Certificate({
            certificateId: certificateId,
            certificateHash: certificateHash,
            issuer: issuer,
            issuedAt: block.timestamp,
            exists: true
        });
        usedHashes[certificateHash] = true;

        emit CertificateRegistered(certificateId, certificateHash, issuer, block.timestamp);
    }

    function verifyCertificate(
        string calldata certificateId
    ) external view returns (bool exists, bytes32 certificateHash, string memory issuer, uint256 issuedAt) {
        Certificate memory certificate = certificates[certificateId];
        return (
            certificate.exists,
            certificate.certificateHash,
            certificate.issuer,
            certificate.issuedAt
        );
    }
}
