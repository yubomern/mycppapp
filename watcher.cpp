#include <iostream>
#include <fstream>
#include <filesystem>
#include <thread>
#include <chrono>
#include <condition_variable>
#include <mutex>
#include <atomic>
#include <memory>

namespace fs = std::filesystem;

struct SharedData {
    std::string config_content;
    std::atomic<bool> updated{false};
};

std::mutex mtx;
std::condition_variable cv;
std::atomic<bool> stop_flag{false};

void watcher(const std::string &file_path, std::shared_ptr<SharedData> data) {
    auto last_time = fs::last_write_time(file_path);

    while (!stop_flag) {
        std::this_thread::sleep_for(std::chrono::seconds(1));

        auto new_time = fs::last_write_time(file_path);
        if (new_time != last_time) {
            last_time = new_time;

            std::ifstream in(file_path);
            if (in) {
                std::string content((std::istreambuf_iterator<char>(in)),
                                     std::istreambuf_iterator<char>());
                {
                    std::lock_guard<std::mutex> lock(mtx);
                    data->config_content = content;
                    data->updated = true;
                }
                cv.notify_one();
                std::cout << "[Watcher] File changed, notified workers\n";
            }
        }
    }
}

void worker(const std::string &name, std::shared_ptr<SharedData> data) {
    while (!stop_flag) {
        std::unique_lock<std::mutex> lock(mtx);
        cv.wait(lock, [&] { return data->updated || stop_flag; });

        if (stop_flag) break;

        std::string local_copy = data->config_content;
        data->updated = false;
        lock.unlock();

        std::cout << "[" << name << "] Processing new config:\n";
        std::cout << local_copy << "\n";
    }
}

int main() {
    std::string file = "config.txt";

    // shared data
    auto data = std::make_shared<SharedData>();

    // start watcher + worker
    std::thread t1(watcher, file, data);
    std::thread t2(worker, "Worker1", data);

    std::cout << "Watching file: " << file << "\n";
    std::cout << "Edit and save the file to trigger updates.\n";
    std::cout << "Press Enter to exit...\n";
    std::cin.get();

    stop_flag = true;
    cv.notify_all();

    t1.join();
    t2.join();

    return 0;
}
