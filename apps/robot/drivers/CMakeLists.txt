cmake_minimum_required(VERSION 3.16)
project(robot_drivers)

if(CMAKE_SYSTEM_PROCESSOR STREQUAL "aarch64")
  include(FetchContent)
  fetchcontent_declare(orbbec_sdk
    URL https://github.com/orbbec/OrbbecSDK_v2/releases/download/v2.9.3/OrbbecSDK_v2.9.3_202607151523_2f6561c_linux_arm64.tar.gz
    URL_HASH SHA256=ce2c476c283b932181b04daf44debadff9e4a743344bd69eecf34f8c18009ac1
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE
  )
  fetchcontent_makeavailable(orbbec_sdk)
  find_package(OrbbecSDK REQUIRED CONFIG PATHS ${orbbec_sdk_SOURCE_DIR}/lib NO_DEFAULT_PATH)
endif()

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_module(src/adafruit_bno085_i2c.py)
install(FILES src/pwm_dir_motor_driver.py src/rpicam_mjpeg.py src/analog_throttle_wheel.py src/sysfs_pwm.py src/servo_calibration.py DESTINATION "${PYTHON_INSTALL_DIR}")
install(PROGRAMS src/adafruit_bno085.py DESTINATION lib/${PROJECT_NAME} RENAME adafruit_bno085)
install(PROGRAMS src/ublox_flash.py DESTINATION lib/${PROJECT_NAME} RENAME ublox_flash)
install(PROGRAMS src/rpicam_mjpeg_client.py DESTINATION lib/${PROJECT_NAME} RENAME rpicam_mjpeg_client)
install(PROGRAMS src/luxonis_oak_d_sr.py DESTINATION lib/${PROJECT_NAME} RENAME luxonis_oak_d_sr)
install(PROGRAMS src/luxonis_oak_d_pro_w_poe.py DESTINATION lib/${PROJECT_NAME} RENAME luxonis_oak_d_pro_w_poe)
install(PROGRAMS src/odrive_motor_driver.py DESTINATION lib/${PROJECT_NAME} RENAME odrive_motor_driver)
install(PROGRAMS src/reverse_beeper.py DESTINATION lib/${PROJECT_NAME} RENAME reverse_beeper)
install(PROGRAMS src/usb_webcam.py DESTINATION lib/${PROJECT_NAME} RENAME usb_webcam)
install(PROGRAMS src/svd48v_motor_driver.py DESTINATION lib/${PROJECT_NAME} RENAME svd48v_motor_driver)
install(PROGRAMS src/roboteq_motor_driver.py DESTINATION lib/${PROJECT_NAME} RENAME roboteq_motor_driver)
install(PROGRAMS src/analog_throttle_motor_driver.py DESTINATION lib/${PROJECT_NAME} RENAME analog_throttle_motor_driver)
install(PROGRAMS src/pwm_servo_driver.py DESTINATION lib/${PROJECT_NAME} RENAME pwm_servo_driver)

find_package(rclcpp REQUIRED)
find_package(robot_platform_msgs REQUIRED)
find_package(Threads REQUIRED)

include(FetchContent)
fetchcontent_declare(lg
  URL https://github.com/joan2937/lg/archive/refs/tags/v0.2.2.tar.gz
  URL_HASH SHA256=b08d8569d6dc8fa91a42ba1e37f620fdcb19d6bf2330e4b7d7301431ddbe124c
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE
)
fetchcontent_makeavailable(lg)

set(rgpio_shim ${CMAKE_CURRENT_SOURCE_DIR}/src/rgpio)
add_library(rgpio_client STATIC
  ${lg_SOURCE_DIR}/rgpio.c
  ${lg_SOURCE_DIR}/lgCfg.c
  ${lg_SOURCE_DIR}/lgErr.c
  ${lg_SOURCE_DIR}/lgDbg.c
  ${lg_SOURCE_DIR}/lgMD5.c)
target_include_directories(rgpio_client PUBLIC ${lg_SOURCE_DIR} PRIVATE ${rgpio_shim})
target_compile_options(rgpio_client PRIVATE -std=gnu17 -w -include ${rgpio_shim}/portability.h)
set_target_properties(rgpio_client PROPERTIES POSITION_INDEPENDENT_CODE ON)

add_executable(rgpio_pwm_dir_motor_driver src/rgpio_pwm_dir_motor_driver.cpp)
target_compile_features(rgpio_pwm_dir_motor_driver PUBLIC cxx_std_17)
target_link_libraries(rgpio_pwm_dir_motor_driver
  rgpio_client
  Threads::Threads
  rclcpp::rclcpp
  ${robot_platform_msgs_TARGETS})
install(TARGETS rgpio_pwm_dir_motor_driver DESTINATION lib/${PROJECT_NAME})

find_package(hardware_interface REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(realtime_tools REQUIRED)

add_library(diff_drive_hardware SHARED src/diff_drive_hardware.cpp)
target_compile_features(diff_drive_hardware PUBLIC cxx_std_17)
target_link_libraries(diff_drive_hardware PUBLIC
  hardware_interface::hardware_interface
  pluginlib::pluginlib
  rclcpp::rclcpp
  rclcpp_lifecycle::rclcpp_lifecycle
  realtime_tools::realtime_tools
  ${robot_platform_msgs_TARGETS})
pluginlib_export_plugin_description_file(hardware_interface diff_drive_hardware.xml)
install(TARGETS diff_drive_hardware
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin)

if(CMAKE_SYSTEM_PROCESSOR STREQUAL "aarch64")
  if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    add_compile_options(-Wall -Wextra)
  endif()

  find_package(rclcpp_components REQUIRED)
  find_package(ament_index_cpp REQUIRED)
  find_package(diagnostic_updater REQUIRED)
  find_package(sensor_msgs REQUIRED)
  find_package(OpenCV 5 REQUIRED COMPONENTS imgcodecs imgproc)

  find_path(GPIOD_INCLUDE_DIR gpiod.h PATHS /usr/include REQUIRED)
  find_library(GPIOD_LIBRARY gpiod PATHS /usr/lib/aarch64-linux-gnu /usr/lib REQUIRED)

  add_executable(pwm_dir_motor_driver src/pwm_dir_motor_driver.cpp)
  target_compile_features(pwm_dir_motor_driver PUBLIC cxx_std_17)
  target_compile_options(pwm_dir_motor_driver PRIVATE "-idirafter${GPIOD_INCLUDE_DIR}")
  target_link_libraries(pwm_dir_motor_driver
    ${GPIOD_LIBRARY}
    diagnostic_updater::diagnostic_updater
    rclcpp::rclcpp
    ${robot_platform_msgs_TARGETS})
  install(TARGETS pwm_dir_motor_driver DESTINATION lib/${PROJECT_NAME})

  add_executable(rc_pulse_motor_driver src/rc_pulse_motor_driver.cpp)
  target_compile_features(rc_pulse_motor_driver PUBLIC cxx_std_17)
  target_link_libraries(rc_pulse_motor_driver
    rclcpp::rclcpp
    ${robot_platform_msgs_TARGETS})
  install(TARGETS rc_pulse_motor_driver DESTINATION lib/${PROJECT_NAME})

  add_executable(rc_receiver_joy src/rc_receiver_joy.cpp)
  target_compile_features(rc_receiver_joy PUBLIC cxx_std_17)
  target_compile_options(rc_receiver_joy PRIVATE "-idirafter${GPIOD_INCLUDE_DIR}")
  target_link_libraries(rc_receiver_joy
    ${GPIOD_LIBRARY}
    rclcpp::rclcpp
    ${sensor_msgs_TARGETS})
  install(TARGETS rc_receiver_joy DESTINATION lib/${PROJECT_NAME})

  add_library(orbbec_gemini_335l_component SHARED src/orbbec_gemini_335l.cpp)
  target_compile_features(orbbec_gemini_335l_component PUBLIC cxx_std_17)
  target_link_libraries(orbbec_gemini_335l_component
    ob::OrbbecSDK
    ament_index_cpp::ament_index_cpp
    rclcpp::rclcpp
    rclcpp_components::component
    opencv_imgcodecs
    opencv_imgproc
    ${sensor_msgs_TARGETS})
  rclcpp_components_register_node(orbbec_gemini_335l_component
    PLUGIN "robot_drivers::OrbbecGemini335l"
    EXECUTABLE orbbec_gemini_335l)
  set_target_properties(orbbec_gemini_335l_component PROPERTIES INSTALL_RPATH "$ORIGIN")
  install(TARGETS orbbec_gemini_335l_component
    ARCHIVE DESTINATION lib
    LIBRARY DESTINATION lib
    RUNTIME DESTINATION lib/${PROJECT_NAME})
  set_target_properties(orbbec_gemini_335l PROPERTIES INSTALL_RPATH "$ORIGIN/..")
  install(TARGETS orbbec_gemini_335l DESTINATION lib/${PROJECT_NAME})
  file(GLOB orbbec_libraries ${orbbec_sdk_SOURCE_DIR}/lib/libOrbbecSDK.so*)
  install(FILES ${orbbec_libraries} DESTINATION lib)
  install(FILES ${orbbec_sdk_SOURCE_DIR}/lib/OrbbecSDKConfig.xml DESTINATION lib)
  install(DIRECTORY ${orbbec_sdk_SOURCE_DIR}/lib/extensions/ DESTINATION share/${PROJECT_NAME}/extensions)

  find_package(depthai CONFIG REQUIRED)
  find_package(vision_msgs REQUIRED)
  find_package(geometry_msgs REQUIRED)
  find_package(foxglove_msgs REQUIRED)

  add_executable(luxonis_oak_d_pro_w_poe_spatial src/luxonis_oak_d_pro_w_poe_spatial.cpp)
  target_compile_features(luxonis_oak_d_pro_w_poe_spatial PUBLIC cxx_std_17)
  target_link_libraries(luxonis_oak_d_pro_w_poe_spatial
    depthai::core
    Threads::Threads
    rclcpp::rclcpp
    opencv_imgcodecs
    opencv_imgproc
    ${sensor_msgs_TARGETS}
    ${vision_msgs_TARGETS}
    ${geometry_msgs_TARGETS}
    ${foxglove_msgs_TARGETS})
  install(TARGETS luxonis_oak_d_pro_w_poe_spatial DESTINATION lib/${PROJECT_NAME})
endif()

install(DIRECTORY launch DESTINATION share/${PROJECT_NAME} PATTERN "__pycache__" EXCLUDE)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
