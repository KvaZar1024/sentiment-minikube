FROM maven:3.9-eclipse-temurin-21-alpine AS build
WORKDIR /src
COPY pom.xml .
COPY src src
RUN mvn -B -q package && jlink --add-modules java.se,jdk.unsupported,jdk.crypto.ec,jdk.management --strip-debug --no-header-files --no-man-pages --compress=zip-6 --output /runtime

FROM alpine:3.22
RUN apk add --no-cache libstdc++ freetype
COPY --from=build /runtime /opt/java
COPY --from=build /src/target/sentiment-1.0.0.jar /app/sentiment.jar
USER 10001:10001
EXPOSE 8080 8081
ENTRYPOINT ["/opt/java/bin/java","-jar","/app/sentiment.jar"]
