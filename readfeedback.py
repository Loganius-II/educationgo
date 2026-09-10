with open('feedback.txt', 'r') as file:
    for line in file:
        print(line.strip())  # Processes one line at a time
        input()
