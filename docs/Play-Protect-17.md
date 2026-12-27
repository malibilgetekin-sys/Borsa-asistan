# Google Play Protect · Android 16 · BIST Intelligence 2.2

[Google Play Protect inceleme formu](https://support.google.com/googleplay/android-developer/contact/protectappeals?hl=tr) · [Google geliştirici rehberi](https://developers.google.com/android/play-protect/warning-dev-guidance)

Bu dosya yalnızca engellenen **17** kodlu APK içindir. 18 kodlu AAB dosyasını göndermeyin. Formun güncel alanları ve hesap şartları bu ortamdan doğrulanamadı. Ücretli kayıt başlatmayın.

## Forma kopyalanacak bilgiler

- App name — BIST Intelligence 2.2
- Package name — `com.kisiselborsa.asistani.migration`
- Version name — `2.2-ForInvest-test-migration`
- Version code — `17`
- Distribution — Outside Google Play, GitHub direct APK download
- Device — Android 16
- APK SHA-256 — `dbe75231d81888422ab5ec1d54139f06b056901eb308bfb0c0f9c6011239af7a`
- Signing certificate SHA-256 — `f44f2cecc7024db97dcec059c89306cb222a18be62f1081f87d7b1ed01428329`

APK download URL

```
https://github.com/malibilgetekin-sys/Borsa-asistan/raw/17ae0c526d878c23f47db05ebcf576f66ceaecfe/distribution/BIST-ForInvest-Test.apk
```

## Appeal text

Please review the Play Protect installation block for BIST Intelligence 2.2 (version code 17), distributed outside Google Play for a personal Android 16 device test. The warning cites sensitive data access and financial fraud risk. I have no Play Console account. This is a portfolio assistant, not a disability accessibility tool. Its optional 60-second test uses AccessibilityService to inspect visible ForInvest market data (foreks.android). The report stays on the device. If explicitly selected, the test may click the second user-specified ticker once in a watchlist. It does not enter credentials or submit orders. Installation was blocked before device testing. Please confirm whether the block is a classification error or an installation-source restriction, and advise any required remediation. I am not requesting a security bypass.

## Technical evidence for the reviewer

- Observed warning in Turkish — “Uygulama, cihazınızı korumak için engellendi.” The warning mentions sensitive data, identity theft and financial fraud. No malware family was identified in the screenshot.
- SDK minimum 23, target 35. APK signatures v2 and v3 verified. The same signing certificate was used for the archived 1.7 APK. Signature validity alone does not establish application safety.
- Declared permissions in the packaged manifest — INTERNET, ACCESS_NETWORK_STATE, WAKE_LOCK, POST_NOTIFICATIONS, RECEIVE_BOOT_COMPLETED and com.google.android.c2dm.permission.RECEIVE. The exported accessibility service is protected by android.permission.BIND_ACCESSIBILITY_SERVICE.
- Service configuration — package filter foreks.android, window content retrieval enabled, gesture dispatch disabled. Node ACTION_CLICK is separately supported. No screen capture or OCR is used by this service. Filtering does not guarantee that all visible text is non-sensitive.
- The reader checks the installer, active package, window and lock state. It rejects password and editable nodes. Its local report is separate from the app’s network-enabled portfolio, server synchronization and notification functions. No claim of successful on-device execution is made.
- Reproduction — on Android 16 with Google Play Protect enabled, opening the downloaded APK from Downloads produced the warning before installation. The user reports removal of the previous app did not resolve the block.

[Manifest](https://github.com/malibilgetekin-sys/Borsa-asistan/blob/17ae0c5/app/src/main/AndroidManifest.xml) · [Service configuration](https://github.com/malibilgetekin-sys/Borsa-asistan/blob/17ae0c5/app/src/main/res/xml/forinvest_reader.xml) · [Reader and single click](https://github.com/malibilgetekin-sys/Borsa-asistan/blob/17ae0c5/app/src/main/java/com/kisiselborsa/asistani/ForInvestReader.java) · [Consent UI](https://github.com/malibilgetekin-sys/Borsa-asistan/blob/17ae0c5/app/src/main/java/com/kisiselborsa/asistani/MainActivity.java#L1148-L1180)
