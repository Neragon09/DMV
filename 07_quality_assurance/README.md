# QA gate
Lịch sử QA được import nguyên byte trong 05_versions. v4.6 report tại ../v4.6/qa/fit_report.json; Actions build #2: https://github.com/Neragon09/DMV/actions/runs/47835782369.
Numerical gate đã chạy: 4264 vertices, 4238 quads, 0 non-manifold edges (cạnh >2 mặt), 0 degenerate triangles, 0 flips so với aligned; 50 open boundary edges. 11.477 -> 10.893 mm nearest-sample, không phải identity accuracy.
Chưa đạt: semantic landmark fit, visual approval, self-intersection, eye/mouth collision, UV, neck weld, full-body measurement và Blender runtime. v4.6.1 chỉ kiểm tra ZIP CRC, hash nhập Git, không chạy lại geometry.
