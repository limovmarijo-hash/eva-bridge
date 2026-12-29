# Project 4 — Spiral cycle 94: Windows handle-based hard-link publication probe

## Why this cycle exists

Cycle 93 fixed the cleanup race, but the Windows publication path still uses os.link(source_path, target_path) bracketed by file-identity checks. A source pathname could theoretically be replaced between the final check and the path-based link call. The post-link identity check rejects a mismatch, but it does not remove the untrusted target artifact.

## Native API research

Microsoft documents FILE_LINK_INFORMATION as the structure for creating an NTFS hard link to an existing file object. ReplaceIfExists=false means the operation fails if the destination already exists. The structure accepts a RootDirectory handle and a relative destination name, allowing the operation to identify the destination directory by handle rather than re-resolving a full path.

Microsoft's FILE_INFORMATION_CLASS enumeration identifies:
- FileLinkInformation = 11
- FileLinkInformationEx = 72, available starting with Windows 10 version 1809.

The FileLinkInformationEx structure uses Flags; zero means no replace/POSIX override. NtSetInformationFile documentation says user-mode callers use the NtSetInformationFile name rather than ZwSetInformationFile.

Sources:
- https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/ns-ntifs-_file_link_information
- https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/wdm/ne-wdm-_file_information_class
- https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/nf-ntifs-ntsetinformationfile

This is a native NT API path, not the public SetFileInformationByHandle API. The documentation is primarily driver/DDI documentation; user-mode behavior must be verified experimentally and must not be assumed portable to every filesystem or Windows release.

## Cycle 94 test-first probe

Adds Windows-only tests for both information classes 11 and 72:
1. Publish a hard link by the already-open source file handle into an opened destination-directory handle.
2. Verify create-if-absent behavior when the destination already exists.
3. Replace the source pathname while retaining the original open handle, then verify the operation either publishes the original object or fails closed. It must never publish the replacement now occupying the old pathname.

The test is isolated from production code. No changes to ResponseTempFile or Relay.import_gpt_responses are made in this cycle.

## Acceptance and boundaries

A passing probe would provide a candidate for replacing Windows os.link path-based publication. It would still require importer-level integration tests for target-directory replacement, collision, cleanup, and local Windows 10 validation before production use.

A failure rejects the tested native class/structure combination; do not silently fall back to unsafe path-based linking in the probe.

No production importer, installer, local runtime, stable activation, or main changes. No merge, new dependencies, secrets, paid services, financial activity, or local Lenovo changes.

## Exact-head results — 2026-12-29

Code/test head: bb2511e3e0abf42c058e38a1def8cd80fe6b4392. GitHub Actions run [52448621383](https://github.com/limovmarijo-hash/eva-bridge/actions/runs/52448621383).

All six Windows native-link tests passed. Both FileLinkInformationEx (class 72) and legacy FileLinkInformation (class 11) behaved as follows:

- Normal source name: STATUS_SUCCESS (0x00000000); the destination contains the original payload and the open file object's link count is 2.
- Existing destination: STATUS_OBJECT_NAME_COLLISION (0xC0000035); the existing target is unchanged and the source object's link count remains 1.
- Source pathname replaced before publication: STATUS_ACCESS_DENIED (0xC0000022); no destination is created, the replacement remains untouched, and the original open object has zero links.

This is the desired fail-closed behavior: the handle-based operation never links the replacement pathname. Class 72 is the modern FileLinkInformationEx route and is supported from Windows 10 version 1809; the user's recorded Windows 10 build 19045 is newer, but no test has been run on the Lenovo itself. The GitHub Windows runner is the only verified environment so far.

### Destination-directory identity mapping

The follow-up Windows probe also compared GetFileInformationByHandle on the opened inbox directory with Python os.stat:
- Native handle identity: (VolumeSerialNumber, FileIndex).
- Python stat identity: (st_dev, st_ino).
- The file index matched st_ino exactly on the GitHub Windows runner; st_dev did not equal the volume serial number.

The production candidate therefore compares the directory handle's file index with the captured st_ino, and compares the directory volume serial with the source file handle's volume serial. It does not incorrectly compare Windows st_dev to VolumeSerialNumber.
