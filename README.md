# HE_STR

单条 STR 查询的 C++17 工程骨架，使用 Microsoft SEAL。当前可编译并检查 BFV 批处理上下文和查询缺失阈值。主程序不会执行真实检索，尚未实现的业务接口会抛出 `std::logic_error`。

## 目录

```text
HE_STR/
├── CMakeLists.txt
├── config.json              面板、阈值、数据路径和加密参数示例
├── query.json               一条合成查询
├── include/                 data.h、crypto.h、matching.h、evaluation.h、utils.h
├── src/                     main.cpp 和五个模块的实现
├── test/                    test.cpp、benchmark.cpp
├── data/                    STRDistribution.txt，预留本地 profiles.sqlite
├── results/                 本地输出
├── build/                   本地编译目录
└── README.md
```

## 编译与检查

使用 CMake 3.22+ 和支持 C++17 的编译器。先安装带 CMake 配置的 [Microsoft SEAL](https://github.com/microsoft/SEAL)。本地验证使用 4.7.3。若安装在自定义目录，配置时追加 `-DCMAKE_PREFIX_PATH=/path/to/seal/install`。

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
./build/he_str
```

使用多配置生成器时，构建命令加 `--config Release`，测试命令加 `-C Release`。程序显示 SEAL 版本、8192 个槽和骨架状态即可。测试不需要数据库。`he_str_benchmark` 只预留性能测试入口。

## 后续实现顺序

1. `data.cpp` 读取配置、单条查询和参考批次。两个 JSON 当前是模板，程序尚未解析。保留纯合双拷贝与微变异标签。频率表是合成数据的分布输入，人员检索仍需要本地人员库。
2. `utils.cpp` 检查查询资格。默认 17 个常染色体位点，最多缺失 2 个整个位点。15 个位点全部一致可以命中。提供 17 个但有 2 个冲突时不能命中。
3. `crypto.cpp` 在客户端生成密钥、编码、加密和解密。当前 BFV 参数仅用于初始化检查。私钥仅留在客户端。
4. `matching.cpp` 在服务端逐批计算，只忽略查询中确实缺失的位点。返回全部匹配结果，排除填充槽。
5. `evaluation.cpp` 按同版人员库统计的等位基因频率、有效位点和检索人数计算 RMP、LR 及整库偶然匹配风险。风险目标与实际命中状态分开记录。

请将真实查询、私钥、SQLite 数据和结果留在本地。仓库中的查询仅供演示。
