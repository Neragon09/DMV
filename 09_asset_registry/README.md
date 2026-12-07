# Asset registry
[Drive folder](https://drive.google.com/drive/folders/1MztjMF102dTtCGEdlKeC3qnutH317QrE). [manifest.json](manifest.json): 10 archive, 209 member, SHA-256 theo byte gốc. 100 file văn bản được nhập Git với đường dẫn git_path; các member còn lại lấy từ ZIP. Manifest bao gồm cả manifest lịch sử dưới dạng member, nhưng không tự hash chính nó. 
| Archive | Drive file ID |
|---|---|
| DMV_MASTER_shared.zip | 1GnDXXgg4P6psWuSgUNQUzhiDnnbl7-H9 |
| DMV_MASTER_v1.0.zip | 1xsspcD8Y5PhFgSk2HJBElp3vuws5aABK |
| DMV_MASTER_v2.0.zip | 1dleKrWgr_1qSODGeroa9b9gMChzp8B3y |
| DMV_MASTER_v3.0.zip | 1cZZyR6ideMoXv3FKUsB70OICJ5wnqTCr |
| DMV_MASTER_v4.0.zip | 1BdPKCzaJYUnDcvZcyZ6YK1v-1lUq8ImE |
| DMV_MASTER_v4.1.zip | 1YBQ9bRYUtK0peam9tImhXQ2mTGFXZmCU |
| DMV_MASTER_v4.2.zip | 1rCvFD6n9C5qQ7CpncSJ_ybZQu8gDUaA- |
| DMV_MASTER_v4.3.zip | 1V3sdUrofQskG1tTYn-e097YMK_KR7zqW |
| DMV_MASTER_v4.4.zip | 1ME_gAKel7_-ekJwDM8Pmyv9lUyVVT2Mc |
| DMV_3D_Reconstruction_v4.5.zip | 1JjlSPLn96SdtzXDH4wm_8z1OsbYSouLy |
File DMV_v461_source_transfer.txt trên Drive là bản vận chuyển/recovery của phần văn bản, không phải tài sản hình học. Không cấp quyền công khai. v4.6 candidate lưu trực tiếp trong GitHub và Actions artifact có hạn lưu 7 ngày; source Git vẫn giữ.

## v4.7
Candidate và pipeline: [v4.7](../v4.7). [Source landmark provenance](../v4.7/source/landmarks_photo.json) ghi SHA-256 ảnh nguồn và blob của mesh v4.6. [QA report](../v4.7/qa/fit_report.json). Candidate OBJ Git blob `472d851ee66a62086a744fbe8c987a6c0e4d87e6`; QA blob `12f6ca9aa5fdd6de5fb51746b69c1104719ab840`. Ảnh gốc không commit lại; manifest lịch sử 209 member giữ nguyên.

## v4.7.1
[Mesh, QA, render and reproducible Python](../v4.7.1). [Manifest](../v4.7.1/manifest.json) records SHA-256 and Git blob IDs. Original photo retained privately; no photo committed. Temporary Drive transfer text files `DMV_v471_transfer_code.txt` and `DMV_v471_transfer_preview.txt` contain the same committed deliverables in base64; not new mesh baselines.

## v4.8 experimental batch
[Batch sources and QA](../v4.8/batch), [manifest](../v4.8/batch/manifest.json), [full ZIP on private Drive](https://drive.google.com/file/d/1SrVSzLaH8OmtpvseWgw48qkJM61gBoG5/view). OBJ/GLB in ZIP only. Transfer file DMV_v48_transfer.txt is a duplicate transport copy, not a new baseline. v4.4 and v4.7.1 remain intact; identity and neck approval pending.
