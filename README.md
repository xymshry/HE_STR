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
├── third_party/SEAL/        自行放入的 Microsoft SEAL 源码，Git 忽略此目录
├── data/                    STRDistribution.txt，预留本地 profiles.sqlite
├── results/                 本地输出
├── build/                   本地编译目录
└── README.md
```

## Ubuntu 首次构建

需要 CMake 3.22+、C 编译器和支持 C++17 的 C++ 编译器。下列命令在 HE_STR 根目录执行。将 [Microsoft SEAL](https://github.com/microsoft/SEAL) 完整源码放在 `third_party/SEAL/`，保留上游许可证。验证用版本为 4.7.3。该目录由你维护，不随仓库分发。

```bash
test -f third_party/SEAL/CMakeLists.txt &&
test -f third_party/SEAL/native/src/seal/seal.h &&
cmake -S . -B build/local-seal -DCMAKE_BUILD_TYPE=Release &&
cmake --build build/local-seal --parallel 4 &&
ctest --test-dir build/local-seal --output-on-failure &&
./build/local-seal/he_str
```

如果第一步没有通过，检查目录大小写和是否多套了一层 `SEAL-4.7.3/`。直接运行上面的 CMake 配置命令也会显示缺失路径。项目用 `add_subdirectory` 一起编译静态库，关闭依赖下载、可选扩展和 SEAL 自带的示例与测试。无需安装系统 SEAL 或设置 `SEAL_DIR`。

程序应显示 SEAL 版本、8192 个槽和骨架状态。测试无需数据库。`he_str_benchmark` 只预留性能测试入口。

## Ubuntu 更新

更新 HE_STR 时，在项目根目录检查本地改动，保存有用的修改后执行以下命令。若当前不在 main 分支，请先确认分支再切换。

```bash
git status --short --branch
git switch main && git pull --ff-only origin main
git log -1 --oneline
```

拉取成功后，重新执行上面的构建和测试命令。首次从旧的系统库配置切换时，使用新的 `build/local-seal` 目录，保留原有的 `build/`。

更新 SEAL 时，保留旧源码备份，再将新版本完整放到同一路径。将构建命令中的所有 `build/local-seal` 换成新的目录名，例如 `build/seal-4.7.3`，编译后检查程序输出的版本号。`git pull` 只更新 HE_STR，不会升级本地 SEAL。避免使用会删除被忽略文件的 `git clean -fdx`。

## 后续实现顺序

1. `data.cpp` 读取配置、单条查询和参考批次。两个 JSON 当前是模板，程序尚未解析。保留纯合双拷贝与微变异标签。频率表是合成数据的分布输入，人员检索仍需要本地人员库。
2. `utils.cpp` 检查查询资格。默认 17 个常染色体位点，最多缺失 2 个整个位点。15 个位点全部一致可以命中。提供 17 个但有 2 个冲突时不能命中。
3. `crypto.cpp` 在客户端生成密钥、编码、加密和解密。当前 BFV 参数仅用于初始化检查。私钥仅留在客户端。
4. `matching.cpp` 在服务端逐批计算，只忽略查询中确实缺失的位点。返回全部匹配结果，排除填充槽。
5. `evaluation.cpp` 按同版人员库统计的等位基因频率、有效位点和检索人数计算 RMP、LR 及整库偶然匹配风险。风险目标与实际命中状态分开记录。

请将真实查询、私钥、SQLite 数据和结果留在本地。仓库中的查询仅供演示。
