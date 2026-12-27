# Thống kê Tập dữ liệu

## Tiếng Việt

### Tổng quan

Cơ sở dữ liệu từ điển SQLite này chứa dữ liệu dịch tiếng Anh-Việt toàn diện với thông tin ngôn ngữ học hỗ trợ, ví dụ câu hoàn chỉnh và phiên âm IPA 100%.

### Thống kê cốt lõi

| Chỉ số                   | Số lượng |
| ------------------------ | -------- |
| Từ tiếng Anh             | 121,099  |
| Từ tiếng Việt            | 0        |
| Tổng số từ               | 121,099  |
| Định nghĩa tiếng Việt    | 178,159  |
| Cặp từ-định nghĩa        | 196,154  |
| Phiên âm IPA             | 122,959  |
| Câu ví dụ                | 196,154  |
| Kích thước cơ sở dữ liệu | ~48.6 MiB |

### Phạm vi định nghĩa

| Danh mục          | Số lượng | Phần trăm |
| ----------------- | -------- | --------- |
| Cặp từ-định nghĩa | 196,154  | 100%      |
| Cặp có ví dụ      | 196,154  | 100%      |
| Cặp thiếu ví dụ   | 0        | 0%        |

### Phạm vi phiên âm

| Danh mục        | Số lượng | Phần trăm |
| --------------- | -------- | --------- |
| Tổng số từ      | 121,099  | 100%      |
| Từ có IPA       | 121,099  | 100%      |
| Từ không có IPA | 0        | 0%        |

### Từ vựng vật lý đại cương

Đã tích hợp 2.858 bản ghi vật lý, bổ sung 1.666 mục từ chính và 1.880 nghĩa, đồng thời sửa 70 nghĩa tiếng Việt. Các biến thể chính tả bổ sung thêm 60 mục từ, 68 nghĩa và 11 nghĩa được sửa. Xem [báo cáo tích hợp](data/physics/integration_report.md).

### Từ vựng toán học, hóa học và sinh học

Đợt làm giàu từ vựng toán học, hóa học và sinh học tích hợp 5.024 bản ghi theo mục từ, từ loại và nghĩa (lần lượt 1.457, 1.459 và 2.108). Đợt này bổ sung 2.704 mục từ chính, 3.470 nghĩa và sửa 861 nghĩa hiện có. Các biến thể chính tả bổ sung thêm 91 mục từ và 135 nghĩa. Xem [báo cáo tích hợp](data/science_integration_report.md).

### Từ vựng nhân văn, địa lý và khoa học Trái Đất

Đợt làm giàu từ vựng văn học và ngôn ngữ học, lịch sử, địa lý, khảo cổ học và nhân học, khoa học Trái Đất tích hợp 7.495 bản ghi theo mục từ, từ loại và nghĩa (lần lượt 2.172, 1.315, 1.572, 1.054 và 1.382). Đợt này bổ sung 3.619 mục từ chính, 4.794 nghĩa và sửa 1.849 nghĩa hiện có. Các biến thể chính tả bổ sung thêm 170 mục từ và 257 nghĩa. Xem [báo cáo tích hợp](data/humanities_integration_report.md).

### Từ vựng khoa học xã hội và triết học

Đợt làm giàu từ vựng triết học, tâm lý học, xã hội học, giáo dục học và chính trị học tích hợp 3.826 bản ghi theo mục từ, từ loại và nghĩa (lần lượt 495, 941, 634, 924 và 832). Đợt này bổ sung 3.137 mục từ chính, 3.606 nghĩa và sửa 170 nghĩa hiện có. Các biến thể chính tả bổ sung thêm 150 mục từ và 200 nghĩa. Xem [báo cáo tích hợp](data/social_sciences_integration_report.md).

### Từ vựng đa ngành

Đợt làm giàu từ vựng đa ngành (công nghệ và kỹ thuật; kinh tế, kinh doanh và luật; y học và sức khỏe; nông nghiệp, thực phẩm và sản xuất; nghệ thuật, văn hóa và thể thao) tích hợp 6.669 bản ghi theo mục từ, từ loại và nghĩa (lần lượt 1.441, 1.720, 1.300, 986 và 1.222). Đợt này bổ sung 4.357 mục từ chính, 5.950 nghĩa và sửa 571 nghĩa hiện có. Các biến thể chính tả bổ sung thêm 286 mục từ và 367 nghĩa. Xem [báo cáo tích hợp](data/multidisciplinary_integration_report.md).

### Rà soát toàn diện

Đợt rà soát toàn diện tháng 12/2026 kiểm tra tự động mọi mục từ và sửa khoảng 47.000 phiên âm, 9.900 nghĩa và 12.500 câu ví dụ của các mục từ cũ, phần lớn là lỗi ký hiệu và dấu câu. Việc rà soát dùng AI và dữ liệu tham chiếu, chưa có chuyên gia kiểm định. Xem [báo cáo rà soát](data/comprehensive_dictionary_audit_report.md) và [các vấn đề còn mở](data/comprehensive_dictionary_open_questions.md) (tiếng Anh).

### Đặc điểm tệp cơ sở dữ liệu

| Tài sản          | Giá trị   |
| ---------------- | --------- |
| Định dạng        | SQLite 3  |
| Nén              | Không nén |
| Kích thước trang | 4096 byte |
| Mã hóa           | UTF-8     |
| Kích thước tệp   | ~48.6 MiB  |

### Kích thước bảng

| Bảng             | Số bản ghi |
| ---------------- | ---------- |
| words            | 121,099    |
| definitions      | 178,159    |
| word_definitions | 196,154    |
| pronunciations   | 122,959    |

### Tóm tắt tối ưu hóa

- Dọn dẹp từ điển: xóa các mục từ bị lỗi/hỏng (corrupted entries) và các từ mượn/phiên âm tiếng nước ngoài (foreign/transliteration entries).
- Chuẩn hóa ký tự dấu nháy đơn (apostrophes) đối với tất cả các mục từ (headwords).
- Thêm các câu ví dụ tiếng Anh dễ hiểu cho người học (chuẩn hóa và thay thế 18,636 ví dụ dạng fragment/mảnh thành các câu hoàn chỉnh chứa chính xác từ mục từ).
- Đã thêm và sửa rất nhiều dữ liệu IPA so với nguồn minhqnd gốc.
- Khắc phục lỗi sai từ của 15.000+ từ trong từ điển gốc (ví dụ abiliti, fluentli --> ability, fluently hay số nhiều zippers --> zipper).
- Kiểm tra chính tả (spelling) + loại bỏ cột `definitions.links` không sử dụng.
- Đã loại bỏ hơn 270,000 mục từ không có định nghĩa (không có liên kết `word_definitions`) + các từ nhiễu (không phải ký tự ASCII hoặc chứa các ký tự đặc biệt: `$%!&=[]{}@#^*~\|`).
- Giải quyết triệt để các phiên âm IPA tiếng Anh bị thiếu (độ bao phủ IPA đạt 100%).
- Dọn dẹp các từ không hợp lệ và định nghĩa không còn sử dụng.
- Đã thêm hơn 1,350 thành ngữ (idioms) tiếng Anh thông dụng nhất và hơn 3,000 cụm động từ với định nghĩa tiếng Việt tự nhiên, ví dụ minh họa và phiên âm IPA chuẩn Oxford.
- Chuẩn hóa đồng bộ mã ngôn ngữ `lang_code = 'en'` cho 100% mục từ tiếng Anh.
- Tối ưu hóa tệp CSDL với `PRAGMA optimize`, `ANALYZE`, `VACUUM` và kiểm tra toàn vẹn (`PRAGMA integrity_check`).

---

### Thống kê chỉ mục

Cơ sở dữ liệu bao gồm các chỉ mục được tối ưu hóa trên:

- `words(word, lang_code)` - để tra cứu từ
- `word_definitions(word_id)` - để lấy định nghĩa
- `word_definitions(definition_id)` - để tìm kiếm ngược
- `pronunciations(word_id)` và `pronunciations(word_id, ipa, region)` - để truy cập phiên âm

---

# Dataset Statistics

## English

### Overview

This SQLite dictionary database contains comprehensive English-Vietnamese translation data with supporting linguistic information, complete sentence examples, and 100% IPA coverage.

### Core Statistics

| Metric                 | Count    |
| ---------------------- | -------- |
| English Words          | 121,099  |
| Vietnamese Words       | 0        |
| Total Words            | 121,099  |
| Vietnamese Definitions | 178,159  |
| Word-Definition Pairs  | 196,154  |
| IPA Pronunciations     | 122,959  |
| Example Sentences      | 196,154  |
| Database Size          | ~48.6 MiB |

### Definition Coverage

| Category               | Count   | Percentage |
| ---------------------- | ------- | ---------- |
| Word-Definition Pairs  | 196,154 | 100%       |
| Pairs with Examples    | 196,154 | 100%       |
| Pairs Missing Examples | 0       | 0%         |

### Pronunciation Coverage

| Category          | Count   | Percentage |
| ----------------- | ------- | ---------- |
| Total Words       | 121,099 | 100%       |
| Words with IPA    | 121,099 | 100%       |
| Words without IPA | 0       | 0%         |

All English words now have 100% IPA coverage with 0 missing records.

### General Physics Vocabulary

Integrated 2,858 physics records, adding 1,666 primary headwords and 1,880 senses and correcting 70 Vietnamese meanings. Spelling variants account for a further 60 headwords, 68 senses, and 11 meaning corrections. See the [integration report](data/physics/integration_report.md).

### Mathematics, Chemistry and Biology Vocabulary

The mathematics, chemistry and biology enrichment integrates 5,024 headword–POS–sense records (1,457, 1,459 and 2,108). It adds 2,704 primary headwords and 3,470 senses, and corrects 861 existing meanings. Spelling variants account for a further 91 headwords and 135 senses. See the [integration report](data/science_integration_report.md).

### Humanities, Geography and Earth Science Vocabulary

The literature and linguistics, history, geography, archaeology and anthropology, and Earth science enrichment integrates 7,495 headword–POS–sense records (2,172, 1,315, 1,572, 1,054 and 1,382). It adds 3,619 primary headwords and 4,794 senses, and corrects 1,849 existing meanings. Spelling variants account for a further 170 headwords and 257 senses. See the [integration report](data/humanities_integration_report.md).

### Social Sciences and Philosophy Vocabulary

The philosophy, psychology, sociology, education and political science enrichment integrates 3,826 headword–POS–sense records (495, 941, 634, 924 and 832). It adds 3,137 primary headwords and 3,606 senses, and corrects 170 existing meanings. Spelling variants account for a further 150 headwords and 200 senses. See the [integration report](data/social_sciences_integration_report.md).

### Multidisciplinary Vocabulary

The multidisciplinary enrichment (technology and engineering; economics, business and law; medicine and health; agriculture, food and manufacturing; arts, culture and sports) integrates 6,669 headword–POS–sense records (1,441, 1,720, 1,300, 986 and 1,222). It adds 4,357 primary headwords and 5,950 senses, and corrects 571 existing meanings. Spelling variants account for a further 286 headwords and 367 senses. See the [integration report](data/multidisciplinary_integration_report.md).

### Comprehensive Audit

A full audit in December 2026 screened every entry and corrected about 47,000 transcriptions, 9,900 meanings and 12,500 examples of older entries, mostly notation and punctuation. The review was done with AI and reference data, not by human experts. See the [audit report](data/comprehensive_dictionary_audit_report.md) and the [open questions](data/comprehensive_dictionary_open_questions.md).

### Database File Characteristics

| Property    | Value        |
| ----------- | ------------ |
| Format      | SQLite 3     |
| Compression | Uncompressed |
| Page Size   | 4096 bytes   |
| Encoding    | UTF-8        |
| File Size   | ~48.6 MiB     |

### Table Sizes

| Table            | Record Count |
| ---------------- | ------------ |
| words            | 121,099      |
| definitions      | 178,159      |
| word_definitions | 196,154      |
| pronunciations   | 122,959      |

### Optimization Summary

- Dictionary cleanup: Deleted corrupted entries and approved foreign/transliteration entries.
- Normalized apostrophes across all headwords.
- Learner-friendly example sentences (replaced 18,636 fragment examples with complete sentences containing exact headwords).
- Added and fixed numerous IPA data compared to the original minhqnd source.
- Fixed 15,000+ headwords issue from the original dictionary.
- Spell-checking pipeline and removed unused `definitions.links` column.
- Removed 270,000+ orphaned definition rows (no `word_definitions` link) + noise words (non-ASCII or containing special chars: `$%!&=[]{}@#^*~\|`).
- Resolved all missing English IPAs (100% IPA coverage).
- Added over 1,350 of the most common idioms and over 3,000 phrasal verbs with natural Vietnamese translations, examples, and Oxford IPA.
- Standardized `lang_code = 'en'` across all English headwords.
- Optimized database with `PRAGMA optimize`, `ANALYZE`, `VACUUM` and verified via `PRAGMA integrity_check`.

---

### Index Statistics

The database includes optimized indexes on:

- `words(word, lang_code)` - for word lookups
- `word_definitions(word_id)` - for definition retrieval
- `word_definitions(definition_id)` - for reverse lookups
- `pronunciations(word_id)` and `pronunciations(word_id, ipa, region)` - for pronunciation access
