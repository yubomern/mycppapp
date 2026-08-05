// main.cpp
// Cross-platform example showing tasks sorted by priority,
// condition_variable to wait for completion, shared_ptr shared data,
// process spawn (CreateProcess on Windows, fork+exec on POSIX),
// a logger, and a file-watching thread.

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
std::atomic<int> g_counter{0};
std::atomic<bool> g_stop_watch{false};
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
    out.close();
    g_counter++;
}

// ---------- Cross-platform process spawn ----------
int spawn_process(const std::string& cmd) {
#if defined(_WIN32)
    // CreateProcessA requires a writable buffer for command line
    std::vector<char> cmdbuf(cmd.begin(), cmd.end());
    cmdbuf.push_back('\0');

    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));

    // lpApplicationName = NULL, use command line
    if (!CreateProcessA(nullptr, cmdbuf.data(),
                        nullptr, nullptr, FALSE,
                        CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) {
        std::cerr << "CreateProcess failed: " << GetLastError() << std::endl;
        return -1;
    }

    // Option: wait for process to finish (here we wait)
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
    } else if (pid == 0) {
        // Child
        // Use /bin/sh -c "cmd" for convenience
        execl("/bin/sh", "sh", "-c", cmd.c_str(), (char*)nullptr);
        // If execl fails:
        _exit(127);
    } else {
        // Parent: wait for child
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

            // update shared data
            {
                std::lock_guard<std::mutex> lk(shared->mtx);
                shared->last_message = content;
            }

            // notify any waiter that file has been read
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

// ---------- Task system ----------
struct Task {
    int priority; // higher runs first
    std::string name;
    std::function<void(std::shared_ptr<SharedData>)> func;
};

void run_tasks_sequential_sorted(std::vector<Task> tasks,
                                 std::shared_ptr<SharedData> shared) {
    // sort by priority (descending)
    std::sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) {
        return a.priority > b.priority;
    });

    // We'll use a condition_variable to start next task when previous signals completion.
    std::condition_variable cv;
    std::mutex mtx;
    bool task_done = false;

    for (size_t i = 0; i < tasks.size(); ++i) {
        Task& t = tasks[i];

        // Wrap task so it sets task_done and notifies when finished.
        std::thread worker([&cv, &mtx, &task_done, &t, shared]() {
            {
                std::ostringstream os;
                os << "Task '" << t.name << "' start (priority=" << t.priority << ")";
                logger_append("logger_app.txt", os.str());
            }

            // Execute the task function
            t.func(shared);

            {
                std::ostringstream os;
                os << "Task '" << t.name << "' finished";
                logger_append("logger_app.txt", os.str());
            }

            // signal completion
            {
                std::lock_guard<std::mutex> lk(mtx);
                task_done = true;
            }
            cv.notify_one();
        });

        // Wait for task to complete before launching next
        {
            std::unique_lock<std::mutex> lk(mtx);
            cv.wait(lk, [&task_done]() { return task_done; });
            task_done = false; // reset for next task
        }

        // join worker (it already finished)
        if (worker.joinable()) worker.join();
    }
}

// ---------- Example task functions ----------
void task_spawn_proc(shared_ptr<SharedData> shared, const std::string& cmd) {
    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        shared->value += 1;
    }
    int rc = spawn_process(cmd);
    std::ostringstream os;
    os << "spawn_process('" << cmd << "') returned " << rc;
    logger_append("logger_app.txt", os.str());
}

void task_modify_shared(std::shared_ptr<SharedData> shared, const std::string& message) {
    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        shared->last_message = message;
        shared->value += 10;
    }
    logger_append("logger_app.txt", "modified shared: " + message);
    std::this_thread::sleep_for(std::chrono::milliseconds(500)); // simulate work
}

void task_print_shared(std::shared_ptr<SharedData> shared) {
    std::lock_guard<std::mutex> lk(shared->mtx);
    std::ostringstream os;
    os << "print_shared : last_message size=" << shared->last_message.size()
       << " value=" << shared->value;
    logger_append("logger_app.txt", os.str());
}

// ---------- main ----------
int main() {
    std::cout << "Starting example app\n";

    // Shared object between tasks
    auto shared = std::make_shared<SharedData>();

    // Ensure logger file exists (clear on start)
    {
        std::lock_guard<std::mutex> lk(g_logger_mtx);
        std::ofstream out("logger_app.txt", std::ios::trunc);
        out << "=== Log start ===" << std::endl;
    }

    // Condition variable to be used by watcher to notify readers
    std::condition_variable cv_read;
    std::mutex cv_mtx;
    std::atomic<bool> file_ready{false};

    // Start file watcher thread (reads logger periodically and updates shared->last_message)
    std::thread watcher_thread(watch_log_file, "logger_app.txt", shared,
                               std::ref(cv_read), std::ref(cv_mtx), std::ref(file_ready));

    // Build tasks (demonstration)
    // Adjust commands according to your environment. Here we use harmless commands:
#if defined(_WIN32)
    std::string cmd1 = "cmd.exe /C echo hello_from_cmd";
    std::string cmd2 = "cmd.exe /C echo second_cmd";
#else
    std::string cmd1 = "echo hello_from_sh";
    std::string cmd2 = "echo second_sh";
#endif

    std::vector<Task> tasks;

    // High priority: spawn a process
    tasks.push_back(Task{
        100,
        "spawn_hello",
        [cmd1](std::shared_ptr<SharedData> s) {
            task_spawn_proc(s, cmd1);
        }});

    // Medium priority: modify shared data
    tasks.push_back(Task{
        50,
        "modify_shared",
        [](std::shared_ptr<SharedData> s) {
            task_modify_shared(s, "updated by modify_shared");
        }});

    // Low priority: spawn second process
    tasks.push_back(Task{
        10,
        "spawn_second",
        [cmd2](std::shared_ptr<SharedData> s) {
            task_spawn_proc(s, cmd2);
        }});

    // Lowest: print shared info
    tasks.push_back(Task{
        0,
        "print_shared",
        [](std::shared_ptr<SharedData> s) {
            task_print_shared(s);
        }});

    // Run sorted tasks sequentially; each task will signal when it completes to start next.
    run_tasks_sequential_sorted(std::move(tasks), shared);

    // Wait a bit and then read latest shared data (example of waiting on watcher notifications)
    {
        std::unique_lock<std::mutex> lk(cv_mtx);
        // Wait until watcher has read at least once
        cv_read.wait_for(lk, std::chrono::seconds(1), [&file_ready]() { return file_ready.load(); });
    }

    {
        std::lock_guard<std::mutex> lk(shared->mtx);
        std::cout << "Main: SharedData.last_message size=" << shared->last_message.size()
                  << " value=" << shared->value << "\n";
    }

    // Stop watcher and join
    g_stop_watch.store(true);
    if (watcher_thread.joinable()) watcher_thread.join();

    std::cout << "Finished. logger lines written: " << g_counter.load() << std::endl;
    return 0;
}
