# DMV v4.3 | Local facial topology prototype

Bản thử nghiệm kế thừa trực tiếp mesh v4.2 và các mốc fitting từ ảnh gốc. MakeHuman hm08 được xem xét nhưng tải file thất bại, do đó không có template MakeHuman trong gói. Không phải đầu người production-ready hay bản scan.

## Mở trong Blender
1. Giải nén gói. File > Import > glTF 2.0 > `02_mesh/DMV_Facial_v43.glb`.
2. GLB gồm 5 object: body liên tục, hai nhãn cầu và hai cụm răng nháp. OBJ dùng mét, Z up, -Y trước. GLB dùng mét, Y up theo chuẩn glTF.
3. Hoặc chạy `03_blender/build_dmv_blend.py` trong workspace Scripting. Script nhập GLB, gắn metadata, pack ảnh và lưu .blend mới, không xóa object cũ. Chưa thực thi trong Blender; không có .blend tạo sẵn.
4. `DMV_Head_edit_reference.obj` là bản trích đầu có cổ hở để chỉnh riêng, không phải một phần cần ghép chồng lên body GLB. Body GLB đã có đầu nối liền.

## Thay đổi
Cắt 3 patch tam giác ở hai mắt và miệng; nối 5 vòng lưới mỗi patch, khép kín đáy khoang. Dời nhãn cầu 1,1 mm về phía trước; thêm 2 cụm răng proxy. Dùng dữ liệu landmark v4.2 nhưng không tối ưu fitting ảnh lại. `patch_rings.json` lưu chỉ số vòng trên OBJ body gốc được xuất bởi generator (không áp dụng trực tiếp cho lưới đã merge/reorder). Các vòng được triangulate, chưa phải edge loops quad phục vụ animation. Không dựng mới tai hoặc tóc. Các con số vùng mở là tham số thiết kế, không phải số đo thật.

## QA
Xem `04_qa/validation.json`. Lưới body kín, một thành phần, winding nhất quán; chiều cao và 3 vòng tại mặt cắt đã định đạt dung sai +/-0,5 cm. 54.991 đỉnh ở Z <= 1,398 m giữ nguyên trong sai số số học. Cân nặng 49 kg chỉ là metadata. Chưa kiểm tra self-intersection, va chạm mắt/răng, rig deformation, nhận diện, runtime Blender. Visual review chưa đạt: mép mí/môi gợn, răng proxy chưa tự nhiên, mặt còn giống mannequin. Không dùng kết quả sai số fitting v4.2 như điểm QA mới.

## Tái tạo
Giữ thư mục v4.2 đã giải nén. Python deps: numpy scipy trimesh pillow opencv-python numba. Chạy `python 06_generator/reconstruct.py /path/to/v4.2` rồi `python 06_generator/render_preview.py /path/to/v4.2`. Render cần DejaVu font đường dẫn Linux. Preview là render z-buffer từ mesh, không phải ảnh AI.

## Cổng nghiệm thu trước v5.0
Cần template đầu người có topology chuẩn, fitting nhiều góc nhìn, chỉnh sculpt mắt/mũi/hàm/tai, kiểm tra tương tác mí-nhãn cầu, miệng-răng, đối chiếu silhouette và nghiệm thu ngoại hình với ảnh gốc. Không tự nhận dữ liệu một ảnh là độ sâu thật. MakeHuman asset CC0: https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md ; file hm08 tham chiếu: https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj . Không có asset MakeHuman nào được sử dụng trong phiên bản này.
