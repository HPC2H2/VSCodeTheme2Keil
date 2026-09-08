// Line comment: check color and style
/* Block comment: check color and style */
#include <stdint.h>
#define LED_PIN 13

typedef unsigned int counter_t;
int main(void) {
    const char *message = "Hello, Keil and VS Code!";
    char letter = 'A';
    float voltage = 3.14f;
    counter_t count = 0x2A;
    if (count >= 10 && letter != '\0') {
        count += LED_PIN;
    }
label:
    return count;
}
#if 0
int inactive_code = 42;
#endif
// Place caret next to { to test matching braces.
