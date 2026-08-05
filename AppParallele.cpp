// ConsoleApplication1.cpp : Ce fichier contient la fonction 'main'. L'exécution du programme commence et se termine à cet endroit.
//

// main.cpp




// main.cpp
// C++17 single-file example:
// - tasks sorted by priority
// - sequential mode: each task signals completion to start next
// - parallel mode: run up to N tasks concurrently (but tasks are sorted first)
// - condition_variable used to notify/wait
// - shared_ptr SharedData used between tasks, protected by mutex
// - cross-platform spawn (blocking or non-blocking)
// - log file watcher that notifies via condition_variable

#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
#include <algorithm>
#include <functional>
#include <mutex>
#include <condition_variable>
#include <atomic>
#include <memory>
#include <chrono>
#include <queue>

#if defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#else
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

// ---------- Shared Data ----------
struct SharedData {
    std::mutex mtx;
    std::string last_message;
    int value = 0;
};

// ---------- Globals ----------
std::atomic<int> g_counter{ 0 };
std::atomic<bool> g_stop_watch{ false };
std::mutex g_logger_mtx;

// ---------- Logger ----------
void logger_append(const std::string& path, const std::string& text) {
    std::lock_guard<std::mutex> lk(g_logger_mtx);
    std::ofstream out(path, std::ios::app);
    if (!out) {
        std::cerr << "Logger: can't open " << path << std::endl;
        return;
    }
    out << text << std::endl;
    g_counter.fetch_add(1, std::memory_order_relaxed);
}

// ---------- Cross-platform process spawn ----------
// returns exit code if blocking, or 0 if fire-and-forget started successfully
int spawn_process_blocking(const std::string& cmd) {
#if defined(_WIN32)
    std::vector<char> cmdbuf(cmd.begin(), cmd.end());
    cmdbuf.push_back('\0');

    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));

    if (!CreateProcessA(nullptr, cmdbuf.data(), nullptr, nullptr, FALSE,
        0, nullptr, nullptr, &si, &pi)) {
        std::cerr << "CreateProcess failed: " << GetLastError() << std::endl;
        return -1;
    }

    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD exitCode = 0;
    GetExitCodeProcess(pi.hProcess, &exitCode);
    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    return static_cast<int>(exitCode);
#else
    pid_t pid = fork();
    if (pid == -1) {
        perror("fork");
        return -1;
    }
    else if (pid == 0) {
        execl("/bin/sh", "sh", "-c", cmd.c_str(), (char*)nullptr);
        _exit(127);
    }
    else {
        int status = 0;
        if (waitpid(pid, &status, 0) == -1) {
            perror("waitpid");
            return -1;
        }
        if (WIFEXITED(status)) return WEXITSTATUS(status);
        return -1;
    }
#endif
}

bool spawn_process_background(const std::string& cmd) {
    // Start process without waiting; return true if started
#if defined(_WIN32)
    std::vector<char> cmdbuf(cmd.begin(), cmd.end());
    cmdbuf.push_back('\0');

    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));

    if (!CreateProcessA(nullptr, cmdbuf.data(), nullptr, nullptr, FALSE,
        CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) {
        std::cerr << "CreateProcess failed: " << GetLastError() << std::endl;
        return false;
    }
    // we can close handles and let the child run independently
    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    return true;
#else
    pid_t pid = fork();
    if (pid == -1) {
        perror("fork");
        return false;
    }
    else if (pid == 0) {
        // child: detach from parent's process group and run command
        setsid();
        execl("/bin/sh", "sh", "-c", cmd.c_str(), (char*)nullptr);
        _exit(127);
    }
    else {
        // parent: don't wait
        return true;
    }
#endif
}

// ---------- File-watcher (reads logger file occasionally) ----------
void watch_log_file(const std::string& file_path,
    std::shared_ptr<SharedData> shared,
    std::condition_variable& cv_read,
    std::mutex& cv_mtx,
    std::atomic<bool>& ready_flag) {
    while (!g_stop_watch.load()) {
        std::ifstream in(file_path);
        if (in) {
            std::stringstream ss;
            ss << in.rdbuf();
            std::string content = ss.str();

            {
                std::lock_guard<std::mutex> lk(shared->mtx);
                shared->last_message = content;
            }

            {
                std::lock_guard<std::mutex> lk(cv_mtx);
                ready_flag.store(true);
            }
            cv_read.notify_all();
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(200));
    }
    // final notify
    {
        std::lock_guard<std::mutex> lk(cv_mtx);
        ready_flag.store(true);
    }
    cv_read.notify_all();
}

// ---------- Task definition ----------
enum class ProcessMode { BLOCKING, BACKGROUND };

struct Task {
    int priority; // higher runs first
    std::string name;
    std::function<void(std::shared_ptr<SharedData>)> func;
};

// ---------- Sequential runner: each task must complete before next ----------
void run_tasks_sequential_sorted(std::vector<Task> tasks,
    std::shared_ptr<SharedData> shared) {
    std::sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) {
        return a.priority > b.priority;
        });

    for (auto& t : tasks) {
        logger_append("logger_app.txt", "Starting task '" + t.name + "'");
        // run task synchronously in the current thread (ensures full completion)
        t.func(shared);
        logger_append("logger_app.txt", "Completed task '" + t.name + "'");
    }
}

// ---------- Parallel runner with concurrency limit ----------
// Runs tasks in sorted order but allows up to max_concurrency tasks running at once.
// We still start tasks in priority order. This function waits for all tasks to finish.
void run_tasks_parallel_limited(std::vector<Task> tasks,
    std::shared_ptr<SharedData> shared,
    size_t max_concurrency) {
    if (max_concurrency < 1) max_concurrency = 1;
    std::sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) {
        return a.priority > b.priority;
        });

    std::mutex active_mtx;
    std::condition_variable active_cv;
    size_t active = 0;
    std::vector<std::thread> workers;

    for (auto& t : tasks) {
        // wait until we have a free slot
        std::unique_lock<std::mutex> lk(active_mtx);
        active_cv.wait(lk, [&active, max_concurrency]() { return active < max_concurrency; });
        ++active;

        // start task in new thread
        workers.emplace_back([&active, &active_mtx, &active_cv, t, shared]() mutable {
            logger_append("logger_app.txt", "Parallel start '" + t.name + "'");
            t.func(shared);
            logger_append("logger_app.txt", "Parallel finished '" + t.name + "'");

            {
                std::lock_guard<std::mutex> lk(active_mtx);
                --active;
            }
            active_cv.notify_one();
            });
    }

    // join all workers
    for (auto& th : workers) {
        if (th.joinable()) th.join();
    }
}

// ---------- Example task helpers ----------


void task_modify_shared(std::shared_ptr<SharedData> shared, const std::string& message) {
    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        shared->last_message = message;
        shared->value += 10;
    }
    logger_append("logger_app.txt", "modified shared: " + message);
    std::this_thread::sleep_for(std::chrono::milliseconds(300));
}

void task_print_shared(std::shared_ptr<SharedData> shared) {
    std::lock_guard<std::mutex> lk(shared->mtx);
    std::ostringstream os;
    os << "print_shared : last_message size=" << shared->last_message.size()
        << " value=" << shared->value;
    logger_append("logger_app.txt", os.str());
}



void task_spawn(std::shared_ptr<SharedData> shared, const std::string& cmd, ProcessMode mode);

void task_spawn(std::shared_ptr<SharedData> shared, const std::string& cmd, ProcessMode mode) {
    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        shared->value += 1;
    }
    if (mode == ProcessMode::BLOCKING) {
        int rc = spawn_process_blocking(cmd);
        std::ostringstream os;
        os << "spawn_blocking('" << cmd << "') -> " << rc;
        logger_append("logger_app.txt", os.str());
    }
    else {
        bool ok = spawn_process_background(cmd);
        std::ostringstream os;
        os << "spawn_background('" << cmd << "') -> " << (ok ? "started" : "failed");
        logger_append("logger_app.txt", os.str());
    }
}










// ---------- MAIN ----------
int main() {
    std::cout << "Starting enhanced task runner example\n";

    // Create shared data
    auto shared = std::make_shared<SharedData>();

    // Initialize log file
    {
        std::lock_guard<std::mutex> lk(g_logger_mtx);
        std::ofstream out("logger_app.txt", std::ios::trunc);
        out << "=== Log start ===\n";
    }

    // watcher notification primitives
    std::condition_variable cv_read;
    std::mutex cv_mtx;
    std::atomic<bool> file_ready{ false };

    // Start watcher
    std::thread watcher_thread(watch_log_file, "logger_app.txt", shared,
        std::ref(cv_read), std::ref(cv_mtx), std::ref(file_ready));

    // Setup example commands (adjust as needed)
#if defined(_WIN32)
    std::string cmd1 = "cmd.exe /C echo hello_win";
    std::string cmd2 = "cmd.exe /C timeout /T 1 >nul & echo second_win";
#else
    std::string cmd1 = "echo hello_unix";
    std::string cmd2 = "sh -c 'sleep 1; echo second_unix'";
#endif

    // Build tasks
    std::vector<Task> tasks;
    tasks.push_back(Task{
        100,
        "spawn_blocking_hello",
        [cmd1](std::shared_ptr<SharedData> s) {
            task_spawn(s, cmd1, ProcessMode::BLOCKING);
        } });

    tasks.push_back(Task{
        70,
        "modify_shared",
        [](std::shared_ptr<SharedData> s) {
            task_modify_shared(s, "updated by modify_shared");
        } });

    tasks.push_back(Task{
        50,
        "spawn_background_second",
        [cmd2](std::shared_ptr<SharedData> s) {
            task_spawn(s, cmd2, ProcessMode::BACKGROUND);
        } });

    tasks.push_back(Task{
        10,
        "print_shared",
        [](std::shared_ptr<SharedData> s) {
            task_print_shared(s);
        } });

    // ---------- Choose run mode ----------
    // Mode A: sequential (each task completes before starting next) -> strict order
    // Mode B: parallel_limited -> start tasks in priority order but allow concurrency up to max_concurrency
    enum class RunMode { SEQUENTIAL, PARALLEL_LIMITED };
    RunMode mode = RunMode::SEQUENTIAL; // <-- change here if you want parallel behavior

    if (mode == RunMode::SEQUENTIAL) {
        logger_append("logger_app.txt", "Running in SEQUENTIAL mode");
        run_tasks_sequential_sorted(std::move(tasks), shared);
    }
    else {
        size_t max_concurrency = 2; // tweak as needed
        logger_append("logger_app.txt", "Running in PARALLEL_LIMITED mode, max_concurrency=" + std::to_string(max_concurrency));
        run_tasks_parallel_limited(std::move(tasks), shared, max_concurrency);
    }

    // Wait for watcher to read something (example)
    {
        std::unique_lock<std::mutex> ul(cv_mtx);
        cv_read.wait_for(ul, std::chrono::seconds(1), [&file_ready]() { return file_ready.load(); });
    }

    // Print final shared content
    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        std::cout << "Main: SharedData.last_message size=" << shared->last_message.size()
            << " value=" << shared->value << std::endl;
    }

    // Stop watcher and join
    g_stop_watch.store(true);
    if (watcher_thread.joinable()) watcher_thread.join();

    std::cout << "Done. Logger lines written: " << g_counter.load() << std::endl;
    return 0;
}


