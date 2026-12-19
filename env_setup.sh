# ENV variables
APP_FILE=Example/Example/Env.swift
TEST_FILE=Tests/CourierTests/Env.swift

# Create the app file env. The Example has its own template with no API key in it.
if [[ ! -e $APP_FILE ]]
then
  cp Example/EnvSample.swift $APP_FILE
fi

# Create the test env
if [[ ! -e $TEST_FILE ]]
then
  cp EnvSample.swift $TEST_FILE
fi

echo "🙌 Env files created"
