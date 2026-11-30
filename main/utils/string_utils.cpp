#include "string_utils.h"
#include <cstring>
#include <stdarg.h>
#include <stdexcept>
#include <string>

std::string cut_first_word(std::string &msg, const char delimiter) {
    const int space = msg.find(delimiter);
    const std::string word = space < 0 ? msg : msg.substr(0, space);
    msg = space < 0 ? std::string() : msg.substr(space + 1);
    return word;
}

bool starts_with(const std::string haystack, const std::string needle) {
    return haystack.substr(0, needle.length()) == needle;
}

int csprintf(char *buffer, size_t buffer_len, const char *format, ...) {
    va_list args;

    va_start(args, format);
    const int num_chars = std::vsnprintf(buffer, buffer_len, format, args);
    va_end(args);

    if (num_chars < 0)
        throw std::runtime_error("encoding error");
    if (num_chars > buffer_len - 1)
        throw BufferTooSmallError();

    return num_chars;
}

int csprint_quoted(char *const buffer, const size_t buffer_len, const std::string &text) {
    size_t pos = 0;
    const auto put = [&](const char c) {
        if (pos + 1 >= buffer_len) { // the final '\0' needs a byte as well
            throw BufferTooSmallError();
        }
        buffer[pos++] = c;
    };
    static const char plain[] = "\"\\\n\r\t\b\f", escaped[] = "\"\\nrtbf"; // what the parser resolves in a string literal (ESCAPE_CHAR in parser.h), and JSON as well
    put('"');
    for (const char c : text) {
        const char *const found = c != '\0' ? std::strchr(plain, c) : nullptr;
        if (found != nullptr) {
            put('\\');
            put(escaped[found - plain]);
        } else {
            put(c);
        }
    }
    put('"');
    buffer[pos] = '\0';
    return pos;
}
