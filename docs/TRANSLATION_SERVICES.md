# Caption translation services

Caption translation can use its own language model, or one of three built-in services that need no key: DeepL, Google Translate and Microsoft Translator. The answer provider, answer model and answer context are not affected. Choose it under Settings → Audio & transcription → Caption translation model.

## Built-in services without a key

Select `DeepL（内置免 Key）`, `谷歌翻译（内置免 Key）` or `微软翻译（内置免 Key）`. The English interface shows them as `DeepL (built-in)`, `Google Translate (built-in)` and `Microsoft Translator (built-in)`.

These clients call the upstream service directly over HTTPS. They start no separate program and need no API key. They use unofficial endpoints, so availability and rate limits can change. After an HTTP 429 response the app pauses further requests to that service for at least 60 seconds instead of retrying. It does not switch services automatically.

Chinese, English and Chinese + English captions are supported. Long text is sent in complete segments of at most 1500 UTF-16 units, with the existing caption pre-translation, queue and stale-result protection. For bilingual captions from English source text, the source is reused and only the Chinese translation is requested.

## Removed integrations

The standalone `DLX` service and the paid `Google Cloud Translation` API were removed from the provider list, settings and call paths, and the installer no longer includes DLX. A saved DLX choice migrates to built-in DeepL; a saved Google Cloud choice migrates to built-in Google Translate and clears its model selection. Old tokens and Cloud keys are no longer read or saved.

The built-in DeepL client follows the [DLX](https://github.com/OwO-Network/DLX) protocol; its MIT license is kept in `docs/DLX_LICENSE.txt`. The licenses of the reference projects for the built-in Google and Microsoft clients are kept in `docs/DEEPSEEK_HARNESS_LICENSE.txt`.

## What the tests cover

Automated tests cover request format, bilingual output, cancellation, error messages, long-text completeness, the 429 cool-down, service selection and isolation from answers, migration of old settings, removed controls and the DLX packaging exclusion. They do not check live access to the unofficial endpoints, and request time is not the full speech-to-caption latency.
